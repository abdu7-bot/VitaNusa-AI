export class Product {
  constructor(data) {
    this.id = data.id;
    this.name = data.name;
    this.image = data.image;
    this.category = data.category;
    this.status = data.status;
    this.statusVariant = data.statusVariant || 'warning';
    this.tags = Array.isArray(data.tags) ? data.tags : [];
    this.composition = data.composition;
    this.permit = data.permit;
    this.halal = data.halal;
    this.usage = data.usage;
    this.price = data.price;
    this.stock = data.stock;
    this.summary = data.summary;
    this.note = data.note;
    this.description = data.description;
    this.education = Array.isArray(data.education) ? data.education : [];
    this.whatToCheck = Array.isArray(data.whatToCheck) ? data.whatToCheck : [];
    this.faq = Array.isArray(data.faq) ? data.faq : [];
    this.relatedArticles = Array.isArray(data.relatedArticles) ? data.relatedArticles : [];
  }

  toJSON() {
    return {
      id: this.id,
      name: this.name,
      image: this.image,
      category: this.category,
      status: this.status,
      statusVariant: this.statusVariant,
      tags: this.tags,
      composition: this.composition,
      permit: this.permit,
      halal: this.halal,
      usage: this.usage,
      price: this.price,
      stock: this.stock,
      summary: this.summary,
      note: this.note,
      description: this.description,
      education: this.education,
      whatToCheck: this.whatToCheck,
      faq: this.faq,
      relatedArticles: this.relatedArticles
    };
  }
}

export class Catalog {
  constructor(products = [], whatsappNumber = '') {
    this.items = new Map(products.map((p) => [p.id, p]));
    this.whatsappNumber = whatsappNumber;
  }

  static fromJson(data) {
    const products = Array.isArray(data.products)
      ? data.products.map((p) => new Product(p))
      : [];
    return new Catalog(products, data.whatsappNumber);
  }

  get(id) {
    return this.items.get(id);
  }

  all() {
    return [...this.items.values()];
  }

  related(currentId, limit = 3) {
    return this.all().filter((p) => p.id !== currentId).slice(0, limit);
  }
}

export class Wishlist {
  constructor(key = 'vitanusa:wishlist') {
    this.key = key;
    this.items = this.load();
  }

  load() {
    try {
      const raw = localStorage.getItem(this.key);
      return raw ? new Set(JSON.parse(raw)) : new Set();
    } catch {
      return new Set();
    }
  }

  save() {
    try {
      localStorage.setItem(this.key, JSON.stringify([...this.items]));
    } catch {}
  }

  has(id) {
    return this.items.has(id);
  }

  toggle(id) {
    if (this.items.has(id)) {
      this.items.delete(id);
    } else {
      this.items.add(id);
    }
    this.save();
    return this.items.has(id);
  }

  count() {
    return this.items.size;
  }
}

export class Recent {
  constructor(key = 'vitanusa:recent', limit = 8) {
    this.key = key;
    this.limit = limit;
    this.items = this.load();
  }

  load() {
    try {
      const raw = localStorage.getItem(this.key);
      return raw ? JSON.parse(raw) : [];
    } catch {
      return [];
    }
  }

  save() {
    try {
      localStorage.setItem(this.key, JSON.stringify(this.items));
    } catch {}
  }

  add(id) {
    this.items = this.items.filter((x) => x !== id);
    this.items.unshift(id);
    if (this.items.length > this.limit) this.items.length = this.limit;
    this.save();
  }

  count() {
    return this.items.length;
  }
}
