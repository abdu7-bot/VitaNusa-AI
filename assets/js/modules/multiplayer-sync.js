import { getPublicFirebaseApp } from './user-auth.js';

const MUTATION_STORE = 'vitanusa_mutations';
const CACHE_STORE = 'vitanusa_cache';
const DB_NAME = 'VitaNusaOfflineDB';
const DB_VERSION = 1;

let dbPromise = null;
const failureCallbacks = new Map();

function openDB() {
  if (dbPromise) return dbPromise;
  dbPromise = new Promise((resolve, reject) => {
    const request = indexedDB.open(DB_NAME, DB_VERSION);
    request.onerror = () => reject(request.error);
    request.onsuccess = () => resolve(request.result);
    request.onupgradeneeded = (event) => {
      const db = event.target.result;
      if (!db.objectStoreNames.contains(MUTATION_STORE)) {
        const mutationStore = db.createObjectStore(MUTATION_STORE, { keyPath: 'id', autoIncrement: true });
        mutationStore.createIndex('collection', 'collection', { unique: false });
        mutationStore.createIndex('timestamp', 'timestamp', { unique: false });
        mutationStore.createIndex('synced', 'synced', { unique: false });
      }
      if (!db.objectStoreNames.contains(CACHE_STORE)) {
        db.createObjectStore(CACHE_STORE, { keyPath: 'path' });
      }
    };
  });
  return dbPromise;
}

export const multiplayerSync = {
  async queueMutation(collection, docId, data, operation = 'create') {
    const db = await openDB();
    return new Promise((resolve, reject) => {
      const tx = db.transaction(MUTATION_STORE, 'readwrite');
      const store = tx.objectStore(MUTATION_STORE);
      const mutation = {
        collection,
        docId: docId || null,
        data,
        operation,
        timestamp: Date.now(),
        synced: false,
        retryCount: 0
      };
      const request = store.add(mutation);
      request.onsuccess = () => resolve(request.result);
      request.onerror = () => reject(request.error);
    });
  },

  async flushQueue() {
    if (typeof navigator !== 'undefined' && !navigator.onLine) return { synced: 0, failed: 0 };
    const db = await openDB();
    return new Promise((resolve) => {
      const tx = db.transaction(MUTATION_STORE, 'readwrite');
      const store = tx.objectStore(MUTATION_STORE);
      const index = store.index('synced');
      const request = index.getAll(IDBKeyRange.only(false));
      request.onsuccess = async () => {
        const mutations = request.result;
        let synced = 0;
        let failed = 0;
        for (const mutation of mutations) {
          try {
            await this._executeMutation(mutation);
            await this._markSynced(mutation.id);
            synced++;
          } catch (error) {
            await this._incrementRetry(mutation.id);
            failed++;
            console.warn('Mutation failed, will retry:', error);
          }
        }
        resolve({ synced, failed });
      };
    });
  },

  async _executeMutation(mutation) {
    const { collection, docId, data, operation } = mutation;
    const { getFirestore, collection: fsCollection, doc, setDoc, updateDoc, deleteDoc, deleteField, serverTimestamp } = await import('https://www.gstatic.com/firebasejs/12.15.0/firebase-firestore.js');
    const app = await getPublicFirebaseApp();
    const db = getFirestore(app);

    const ref = docId ? doc(db, collection, docId) : doc(fsCollection(db, collection));
    switch (operation) {
      case 'create': {
        const { __serverTimestamps, ...rest } = data || {};
        const serverFields = {};
        for (const field of (__serverTimestamps || [])) {
          serverFields[field] = serverTimestamp();
        }
        await setDoc(ref, { ...rest, ...serverFields, createdAt: serverTimestamp() });
        break;
      }
      case 'update': {
        const { __serverTimestamps, __deleteFields, ...rest } = data || {};
        const payload = { ...rest };
        for (const field of (__deleteFields || [])) {
          payload[field] = deleteField();
        }
        await updateDoc(ref, payload);
        break;
      }
      case 'delete':
        await deleteDoc(ref);
        break;
    }
  },

  async _markSynced(id) {
    const db = await openDB();
    return new Promise((resolve, reject) => {
      const tx = db.transaction(MUTATION_STORE, 'readwrite');
      const store = tx.objectStore(MUTATION_STORE);
      const request = store.get(id);
      request.onsuccess = () => {
        const mutation = request.result;
        if (mutation) {
          mutation.synced = true;
          const putRequest = store.put(mutation);
          putRequest.onsuccess = () => resolve();
          putRequest.onerror = () => reject(putRequest.error);
        } else resolve();
      };
      request.onerror = () => reject(request.error);
    });
  },

  onMutationFailed(id, callback) {
    if (typeof callback === 'function') failureCallbacks.set(id, callback);
  },

  async _incrementRetry(id) {
    const db = await openDB();
    return new Promise((resolve, reject) => {
      const tx = db.transaction(MUTATION_STORE, 'readwrite');
      const store = tx.objectStore(MUTATION_STORE);
      const request = store.get(id);
      request.onsuccess = () => {
        const mutation = request.result;
        if (mutation) {
          mutation.retryCount = (mutation.retryCount || 0) + 1;
          if (mutation.retryCount > 10) {
            mutation.synced = true;
            const cb = failureCallbacks.get(id);
            if (cb) {
              failureCallbacks.delete(id);
              try { cb(mutation); } catch (e) { console.warn('Failure callback error:', e); }
            }
          }
          const putRequest = store.put(mutation);
          putRequest.onsuccess = () => resolve();
          putRequest.onerror = () => reject(putRequest.error);
        } else resolve();
      };
      request.onerror = () => reject(request.error);
    });
  },

  async subscribeCollection(path, callback) {
    const { getFirestore, collection: fsCollection, doc, onSnapshot, query, where, orderBy, limit } = await import('https://www.gstatic.com/firebasejs/12.15.0/firebase-firestore.js');
    const app = await getPublicFirebaseApp();
    const db = getFirestore(app);

    const isDoc = path.split('/').length % 2 === 0;
    const ref = isDoc ? doc(db, path) : this._buildQuery(db, path);

    const cached = await this.getCachedData(path);
    if (cached) callback(cached, true);

    return onSnapshot(ref, (snapshot) => {
      const data = isDoc ? { id: snapshot.id, ...snapshot.data() } : snapshot.docs.map(d => ({ id: d.id, ...d.data() }));
      this.cacheData(path, data);
      callback(data, false);
    }, (error) => {
      console.warn('Firestore sync error, using cache:', error);
      this.getCachedData(path).then(cached => cached && callback(cached, true));
    });
  },

  _buildQuery(db, path) {
    const parts = path.split('/');
    if (parts.length % 2 === 1) {
      return collection(db, path);
    }
    return collection(db, path);
  },

  async cacheData(path, data) {
    const db = await openDB();
    return new Promise((resolve, reject) => {
      const tx = db.transaction(CACHE_STORE, 'readwrite');
      const store = tx.objectStore(CACHE_STORE);
      const request = store.put({ path, data, timestamp: Date.now() });
      request.onsuccess = () => resolve();
      request.onerror = () => reject(request.error);
    });
  },

  async getCachedData(path) {
    const db = await openDB();
    return new Promise((resolve, reject) => {
      const tx = db.transaction(CACHE_STORE, 'readonly');
      const store = tx.objectStore(CACHE_STORE);
      const request = store.get(path);
      request.onsuccess = () => resolve(request.result?.data || null);
      request.onerror = () => reject(request.error);
    });
  },

  registerSyncHandler() {
    if ('serviceWorker' in navigator) {
      navigator.serviceWorker.addEventListener('message', (event) => {
        if (event.data === 'SYNC_MUTATIONS') {
          this.flushQueue().then(result => {
            console.log('Background sync completed:', result);
          });
        }
      });
    }
    window.addEventListener('online', () => this.flushQueue());
  }
};

multiplayerSync.registerSyncHandler();