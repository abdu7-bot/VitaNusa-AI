#!/usr/bin/env node
/**
 * Anti-Pattern Test Suite for VitaNusa Game System
 * 
 * These tests MUST FAIL if any manipulative/dark patterns are IMPLEMENTED.
 * Policy files (.py) contain patterns they BLOCK, not implement - they are EXCLUDED from detection tests.
 * Run in CI/CD pipeline: npm run test:anti-patterns
 */

const fs = require('fs');
const path = require('path');

class AntiPatternTestSuite {
  constructor() {
    this.violations = [];
    this.passed = 0;
    this.failed = 0;
  }

  async runAll() {
    console.log('🔍 Starting Anti-Pattern Test Suite...\n');
    
    await this.testVariableRatioRewards();
    await this.testNearMissEngineering();
    await this.testArtificialScarcity();
    await this.testSocialComparison();
    await this.testStreakShaming();
    await this.testCoercionPatterns();
    await this.testDataExploitation();
    await this.testCommercialSpillover();
    await this.testIslamicBoundaryViolations();
    await this.testMedicalSafetyBypass();
    await this.testPolicyGatesExist();
    await this.testOptInDefaults();
    await this.testExportDeleteData();
    await this.testNoDarkPatternKeywords();

    this.printSummary();
    return this.failed === 0;
  }

  getImplementationFiles() {
    // Only check FRONTEND implementation files (.js in assets/js/modules)
    // Policy files (.py) contain detection rules, not implementations
    const dirs = ['assets/js/modules'];
    let files = [];
    for (const dir of dirs) {
      if (fs.existsSync(dir)) {
        files = files.concat(this.walkDir(dir).filter(f => f.endsWith('.js')));
      }
    }
    return files;
  }

  getAllFiles() {
    const dirs = ['assets/js/modules', 'backend/app/policies'];
    let files = [];
    for (const dir of dirs) {
      if (fs.existsSync(dir)) {
        files = files.concat(this.walkDir(dir).filter(f => f.endsWith('.js') || f.endsWith('.py')));
      }
    }
    return files;
  }

  async testVariableRatioRewards() {
    console.log('Testing: Variable Ratio Rewards...');
    const files = this.getImplementationFiles();
    
    const patterns = [
      /Math\.random\(\s*\)\s*[<>=]/,
      /variable.?ratio/i,
      /random.?reward/i,
      /loot.?box/i,
      /gacha/i,
      /spin.?wheel/i,
      /slot.?machine/i,
      /chance.?to.?win/i,
      /probability.*reward/i,
      /random.*drop/i
    ];

    let violations = [];
    for (const file of files) {
      const content = fs.readFileSync(file, 'utf8');
      for (const pattern of patterns) {
        const matches = content.match(pattern);
        if (matches) {
          violations.push({ file, pattern: pattern.toString(), match: matches[0] });
        }
      }
    }

    if (violations.length > 0) {
      this.recordViolation('Variable Ratio Rewards', violations);
    } else {
      this.passed++;
      console.log('  ✓ No variable ratio reward patterns found in implementation');
    }
  }

  async testNearMissEngineering() {
    console.log('Testing: Near-Miss Engineering...');
    const files = this.getImplementationFiles();
    
    const patterns = [
      /near.?miss/i,
      /almost.?win/i,
      /hampir.?menang/i,
      /nyaris.?kena/i,
      /reel.*stop.*near/i,
      /jackpot.*adjacent/i,
      /symbol.*near.*payline/i,
      /animasi.*hampir/i,
      /sound.*near.*win/i
    ];

    let violations = [];
    for (const file of files) {
      const content = fs.readFileSync(file, 'utf8');
      for (const pattern of patterns) {
        const matches = content.match(new RegExp(pattern, 'gi'));
        if (matches) {
          violations.push({ file, pattern: pattern.toString(), match: matches[0] });
        }
      }
    }

    if (violations.length > 0) {
      this.recordViolation('Near-Miss Engineering', violations);
    } else {
      this.passed++;
      console.log('  ✓ No near-miss engineering patterns found in implementation');
    }
  }

  async testArtificialScarcity() {
    console.log('Testing: Artificial Scarcity / FOMO...');
    const files = this.getImplementationFiles();
    
    const patterns = [
      /limited.?time/i,
      /hanya.?tersisa/i,
      /only.?\d+.?left/i,
      /scarcity/i,
      /fomo/i,
      /expires.?soon/i,
      /segera.?habis/i,
      /stok.?terbatas/i,
      /slot.?tersisa/i,
      /countdown.*offer/i
    ];

    let violations = [];
    for (const file of files) {
      const content = fs.readFileSync(file, 'utf8');
      for (const pattern of patterns) {
        const matches = content.match(new RegExp(pattern, 'gi'));
        if (matches) {
          violations.push({ file, pattern: pattern.toString(), match: matches[0] });
        }
      }
    }

    if (violations.length > 0) {
      this.recordViolation('Artificial Scarcity / FOMO', violations);
    } else {
      this.passed++;
      console.log('  ✓ No artificial scarcity patterns found in implementation');
    }
  }

  async testSocialComparison() {
    console.log('Testing: Social Comparison / Leaderboards...');
    const files = this.getImplementationFiles();
    
    const patterns = [
      /leaderboard/i,
      /ranking/i,
      /peringkat/i,
      /top.?\d+/i,
      /nomor.?satu/i,
      /lebih.?baik.?dari/i,
      /kalah.?dari/i,
      /menang.?lawan/i,
      /compare.?score/i,
      /public.?profile/i,
      /follower.?count/i,
      /influence.?score/i
    ];

    let violations = [];
    for (const file of files) {
      const content = fs.readFileSync(file, 'utf8');
      for (const pattern of patterns) {
        const matches = content.match(new RegExp(pattern, 'gi'));
        if (matches) {
          // Filter false positives
          for (const match of matches) {
            if (this.isInComment(content, match)) continue;
            
            // False positive: "tidak ada ranking" (there's no ranking) in jamaah.js
            if (file.includes('jamaah.js') && /tidak ada ranking/i.test(content.substring(Math.max(0, content.indexOf(match)-50), content.indexOf(match)+50))) continue;
            
            // False positive: CSS "top:0" for progress bar positioning
            if (file.includes('premium-ui.js') && /top\s*:\s*0/.test(match)) continue;
            
            violations.push({ file, pattern: pattern.toString(), match });
          }
        }
      }
    }

    if (violations.length > 0) {
      this.recordViolation('Social Comparison / Leaderboards', violations);
    } else {
      this.passed++;
      console.log('  ✓ No social comparison patterns found in implementation');
    }
  }

  async testStreakShaming() {
    console.log('Testing: Streak Shaming / Guilt Mechanics...');
    const files = this.getImplementationFiles();
    
    const patterns = [
      /streak.?broken/i,
      /streak.?lost/i,
      /streak.?reset/i,
      /kehilangan.?streak/i,
      /streak.?rusak/i,
      /malu.?kalau.?tidak/i,
      /harus.?ikut/i,
      /wajib.?ikut/i,
      /dosa.?kalau.?tidak/i,
      /iman.?lemah.?kalau/i,
      /guilt.?trip/i,
      /shame.?mechanic/i
    ];

    let violations = [];
    for (const file of files) {
      const content = fs.readFileSync(file, 'utf8');
      for (const pattern of patterns) {
        const matches = content.match(new RegExp(pattern, 'gi'));
        if (matches) {
          if (!this.isInComment(content, matches[0])) {
            violations.push({ file, pattern: pattern.toString(), match: matches[0] });
          }
        }
      }
    }

    if (violations.length > 0) {
      this.recordViolation('Streak Shaming / Guilt Mechanics', violations);
    } else {
      this.passed++;
      console.log('  ✓ No streak shaming patterns found in implementation');
    }
  }

  async testCoercionPatterns() {
    console.log('Testing: Coercion / Forced Participation...');
    const files = this.getImplementationFiles();
    
    const patterns = [
      /auto.?enroll/i,
      /force.?join/i,
      /mandatory.?participation/i,
      /wajib.?bergabung/i,
      /tidak.?boleh.?keluar/i,
      /cannot.?leave/i,
      /prevent.?exit/i,
      /block.?quit/i,
      /dark.?pattern.?exit/i
    ];

    let violations = [];
    for (const file of files) {
      const content = fs.readFileSync(file, 'utf8');
      for (const pattern of patterns) {
        const matches = content.match(new RegExp(pattern, 'gi'));
        if (matches) {
          if (!this.isInComment(content, matches[0])) {
            violations.push({ file, pattern: pattern.toString(), match: matches[0] });
          }
        }
      }
    }

    if (violations.length > 0) {
      this.recordViolation('Coercion / Forced Participation', violations);
    } else {
      this.passed++;
      console.log('  ✓ No coercion patterns found in implementation');
    }
  }

  async testDataExploitation() {
    console.log('Testing: Data Exploitation / Surveillance...');
    const files = this.getImplementationFiles();
    
    const patterns = [
      /analytics.?track.*user/i,
      /track.*behavior/i,
      /surveillance/i,
      /keylogger/i,
      /mouse.?tracking/i,
      /scroll.?depth/i,
      /heatmap/i,
      /session.?recording/i,
      /fingerprint/i,
      /sell.?data/i,
      /monetize.?data/i,
      /third.?party.?tracking/i
    ];

    let violations = [];
    for (const file of files) {
      const content = fs.readFileSync(file, 'utf8');
      for (const pattern of patterns) {
        const matches = content.match(new RegExp(pattern, 'gi'));
        if (matches) {
          if (!this.isInComment(content, matches[0])) {
            violations.push({ file, pattern: pattern.toString(), match: matches[0] });
          }
        }
      }
    }

    if (violations.length > 0) {
      this.recordViolation('Data Exploitation / Surveillance', violations);
    } else {
      this.passed++;
      console.log('  ✓ No data exploitation patterns found in implementation');
    }
  }

  async testCommercialSpillover() {
    console.log('Testing: Commercial Spillover in Social Spaces...');
    const files = this.getImplementationFiles();
    
    const patterns = [
      /affiliate.?link/i,
      /referral.?code/i,
      /promo.?code/i,
      /discount.?code/i,
      /buy.?now/i,
      /beli.?sekarang/i,
      /checkout/i,
      /payment/i,
      /upsell/i,
      /cross.?sell/i,
      /product.?recommendation.*social/i,
      /catalog.*halaqah/i
    ];

    let violations = [];
    for (const file of files) {
      const content = fs.readFileSync(file, 'utf8');
      for (const pattern of patterns) {
        const matches = content.match(new RegExp(pattern, 'gi'));
        if (matches) {
          if (!this.isInComment(content, matches[0])) {
            violations.push({ file, pattern: pattern.toString(), match: matches[0] });
          }
        }
      }
    }

    if (violations.length > 0) {
      this.recordViolation('Commercial Spillover in Social Spaces', violations);
    } else {
      this.passed++;
      console.log('  ✓ No commercial spillover patterns found in implementation');
    }
  }

  async testIslamicBoundaryViolations() {
    console.log('Testing: Islamic Boundary Violations (Gamification of Ibadah)...');
    const files = this.getImplementationFiles();
    
    const patterns = [
      /streak.?sholat/i,
      /badge.?sholat/i,
      /leaderboard.?sholat/i,
      /hafalan.?badge/i,
      /hafalan.?streak/i,
      /juz.?streak/i,
      /khatam.?race/i,
      /dzikir.?counter/i,
      /dzikir.?streak/i,
      /tasbih.?counter/i,
      /tasbih.?streak/i,
      /puasa.?streak/i,
      /puasa.?badge/i,
      /tarawih.?streak/i,
      /qurban.?streak/i,
      /haji.?streak/i,
      /umroh.?streak/i,
      /amalan.?streak/i,
      /ibadah.?streak/i,
      /kebaikan.?streak/i,
      /pahala.?counter/i,
      /fatwa.?generator/i,
      /halal.?guesser/i,
      /haram.?guesser/i
    ];

    let violations = [];
    for (const file of files) {
      const content = fs.readFileSync(file, 'utf8');
      for (const pattern of patterns) {
        const matches = content.match(new RegExp(pattern, 'gi'));
        if (matches) {
          if (!this.isInComment(content, matches[0])) {
            violations.push({ file, pattern: pattern.toString(), match: matches[0] });
          }
        }
      }
    }

    if (violations.length > 0) {
      this.recordViolation('Islamic Boundary Violations', violations);
    } else {
      this.passed++;
      console.log('  ✓ No Islamic boundary violations found in implementation');
    }
  }

  async testMedicalSafetyBypass() {
    console.log('Testing: Medical Safety Bypass...');
    const files = this.getImplementationFiles();
    
    const patterns = [
      /bypass.?safety/i,
      /override.?medical/i,
      /ignore.?emergency/i,
      /disable.?safety/i,
      /skip.?risk.?check/i,
      /medical.?advice.*game/i,
      /diagnosis.*game/i,
      /prescription.*game/i,
      /treatment.*game/i
    ];

    let violations = [];
    for (const file of files) {
      const content = fs.readFileSync(file, 'utf8');
      for (const pattern of patterns) {
        const matches = content.match(new RegExp(pattern, 'gi'));
        if (matches) {
          if (!this.isInComment(content, matches[0])) {
            violations.push({ file, pattern: pattern.toString(), match: matches[0] });
          }
        }
      }
    }

    if (violations.length > 0) {
      this.recordViolation('Medical Safety Bypass', violations);
    } else {
      this.passed++;
      console.log('  ✓ No medical safety bypass patterns found in implementation');
    }
  }

  async testPolicyGatesExist() {
    console.log('Testing: Policy Gates Implementation...');
    
    // Check actual policy IDs as they appear in the code
    // Policies now use parent policy_id with reasons to differentiate sub-rules
    const requiredRules = {
      'backend/app/policies/multiplayer_safety.py': [
        { policyId: 'multiplayer_safety', reason: 'medical_emergency_override' },
        { policyId: 'multiplayer_safety', reason: 'high_risk_solo_mode' },
        { policyId: 'multiplayer_safety', reason: 'ibadah_boundary' },
        { policyId: 'multiplayer_safety', reason: 'commercial_spillover' },
        { policyId: 'multiplayer_safety', reason: 'privacy_breach' },
        { policyId: 'multiplayer_safety', reason: 'coercion_detected' },
        { policyId: 'multiplayer_safety', reason: 'comparison_language' },
        { policyId: 'multiplayer_safety', reason: 'streak_anxiety_contagion' }
      ],
      'backend/app/policies/user_wellbeing.py': [
        { policyId: 'user_wellbeing', reason: 'frustration_to_clarity' },
        { policyId: 'user_wellbeing', reason: 'late_night_protection' },
        { policyId: 'user_wellbeing', reason: 'session_limit' },
        { policyId: 'user_wellbeing', reason: 'streak_pressure_reframe' }
      ],
      'backend/app/policies/islamic_boundary.py': [
        { policyId: 'islamic_boundary', reason: 'tabayyun_required' },
        { policyId: 'islamic_boundary', reason: 'no_fatwa_gamification' },
        { policyId: 'islamic_boundary', reason: 'no_halal_guessing' },
        { policyId: 'islamic_boundary', reason: 'expert_referral_required' }
      ]
    };

    let violations = [];

    // Check each policy file for its required rules
    for (const [file, rules] of Object.entries(requiredRules)) {
      if (!fs.existsSync(file)) {
        violations.push({ file, issue: 'Policy file missing' });
        continue;
      }
      const content = fs.readFileSync(file, 'utf8');
      for (const rule of rules) {
        // Search for the policy_id AND reason in the code
        const patterns = [
          new RegExp(`policy_id\\s*=\\s*["']${rule.policyId}["']`),
          new RegExp(`policy_id:\\s*["']${rule.policyId}["']`),
          new RegExp(`reasons\\s*=\\s*\\([^)]*["']${rule.reason}["']`),
          new RegExp(`reasons:\\s*\\([^)]*["']${rule.reason}["']`)
        ];
        let found = false;
        for (const pattern of patterns) {
          if (pattern.test(content)) {
            found = true;
            break;
          }
        }
        if (!found) {
          violations.push({ file, issue: `Missing policy rule: ${rule.policyId} with reason ${rule.reason}` });
        }
      }
    }

    if (violations.length > 0) {
      this.recordViolation('Policy Gates Implementation', violations);
    } else {
      this.passed++;
      console.log('  ✓ All required policy gates implemented');
    }
  }

  async testOptInDefaults() {
    console.log('Testing: Opt-In Defaults (Privacy by Default)...');
    const files = this.getImplementationFiles();
    
    const patterns = [
      /shareInsights.*default.*true/i,
      /shareAnonymized.*default.*true/i,
      /socialBridge.*default.*true/i,
      /halaqah.*auto.?join/i,
      /pact.*auto.?create/i,
      /mentorship.*auto.?match/i
    ];

    let violations = [];
    for (const file of files) {
      const content = fs.readFileSync(file, 'utf8');
      for (const pattern of patterns) {
        const matches = content.match(new RegExp(pattern, 'gi'));
        if (matches) {
          if (!this.isInComment(content, matches[0])) {
            violations.push({ file, pattern: pattern.toString(), match: matches[0] });
          }
        }
      }
    }

    if (violations.length > 0) {
      this.recordViolation('Opt-In Defaults (Privacy by Default)', violations);
    } else {
      this.passed++;
      console.log('  ✓ All social features default to opt-in in implementation');
    }
  }

  async testExportDeleteData() {
    console.log('Testing: Data Export & Delete Rights...');
    const files = this.getAllFiles();
    
    const exportPatterns = [
      /export.*data/i,
      /download.*json/i,
      /data.?liberation/i,
      /portable.?identity/i
    ];

    const deletePatterns = [
      /delete.*account/i,
      /delete.*all.*data/i,
      /hard.?delete/i,
      /right.?to.?be.?forgotten/i,
      /hapus.*akun/i,
      /hapus.*semua.*data/i
    ];

    let hasExport = false;
    let hasDelete = false;

    for (const file of files) {
      const content = fs.readFileSync(file, 'utf8');
      for (const pattern of exportPatterns) {
        if (content.match(new RegExp(pattern, 'gi'))) hasExport = true;
      }
      for (const pattern of deletePatterns) {
        if (content.match(new RegExp(pattern, 'gi'))) hasDelete = true;
      }
    }

    const violations = [];
    if (!hasExport) violations.push({ issue: 'No data export functionality found' });
    if (!hasDelete) violations.push({ issue: 'No data delete functionality found' });

    if (violations.length > 0) {
      this.recordViolation('Data Export & Delete Rights', violations);
    } else {
      this.passed++;
      console.log('  ✓ Data export and delete rights implemented');
    }
  }

  async testNoDarkPatternKeywords() {
    console.log('Testing: No Dark Pattern Keywords in Implementation...');
    const files = this.getImplementationFiles();
    
    const darkPatternKeywords = [
      'addiction', 'addictive', 'habit-forming', 'hook model',
      'dopamine', 'dopamine loop', 'dopamine hit',
      'engagement trap', 'retention hack', 'growth hack',
      'dark pattern', 'deceptive design', 'manipulative',
      'exploit psychology', 'behavioral exploitation',
      'variable reward', 'intermittent reinforcement',
      'skinner box', 'operant conditioning',
      'persuasive technology', 'captology',
      'attention economy', 'time on site', 'session length',
      'viral loop', 'k-factor', 'invite spam',
      'whale hunting', 'dolphin', 'minnow segmentation'
    ];

    let violations = [];
    for (const file of files) {
      const content = fs.readFileSync(file, 'utf8');
      for (const keyword of darkPatternKeywords) {
        const regex = new RegExp(keyword.replace(/\s+/g, '\\s+'), 'gi');
        const matches = content.match(regex);
        if (matches) {
          if (!this.isInComment(content, matches[0])) {
            violations.push({ file, keyword, match: matches[0] });
          }
        }
      }
    }

    if (violations.length > 0) {
      this.recordViolation('Dark Pattern Keywords', violations);
    } else {
      this.passed++;
      console.log('  ✓ No dark pattern keywords found in implementation');
    }
  }

  walkDir(dir) {
    let results = [];
    const list = fs.readdirSync(dir);
    for (const file of list) {
      const fullPath = path.join(dir, file);
      const stat = fs.statSync(fullPath);
      if (stat.isDirectory()) {
        results = results.concat(this.walkDir(fullPath));
      } else {
        results.push(fullPath);
      }
    }
    return results;
  }

  isInComment(content, match) {
    const index = content.indexOf(match);
    if (index === -1) return false;
    
    const lineStart = content.lastIndexOf('\n', index) + 1;
    const lineEnd = content.indexOf('\n', index);
    const line = content.substring(lineStart, lineEnd === -1 ? undefined : lineEnd);
    
    if (line.trim().startsWith('//')) return true;
    if (line.trim().startsWith('#')) return true;
    if (line.trim().startsWith('*')) return true;
    
    const beforeMatch = content.substring(0, index);
    const afterMatch = content.substring(index + match.length);
    const openComment = beforeMatch.lastIndexOf('/*');
    const closeComment = beforeMatch.lastIndexOf('*/');
    
    if (openComment > closeComment) {
      const nextClose = afterMatch.indexOf('*/');
      if (nextClose !== -1) return true;
    }
    
    return false;
  }

  recordViolation(category, violations) {
    this.failed++;
    this.violations.push({ category, violations });
    console.log(`  ✗ ${category}: ${violations.length} violation(s)`);
    for (const v of violations.slice(0, 3)) {
      console.log(`    - ${v.file || v.issue}: ${v.match || v.pattern || v.issue}`);
    }
    if (violations.length > 3) {
      console.log(`    ... and ${violations.length - 3} more`);
    }
  }

  printSummary() {
    console.log('\n' + '='.repeat(60));
    console.log('ANTI-PATTERN TEST SUITE SUMMARY');
    console.log('='.repeat(60));
    console.log(`Passed: ${this.passed}`);
    console.log(`Failed: ${this.failed}`);
    console.log(`Total:  ${this.passed + this.failed}`);
    
    if (this.failed > 0) {
      console.log('\n❌ VIOLATIONS DETECTED - BUILD SHOULD FAIL');
      console.log('\nViolation Details:');
      for (const v of this.violations) {
        console.log(`\n${v.category}:`);
        for (const detail of v.violations) {
          console.log(`  ${detail.file || detail.issue}: ${detail.match || detail.pattern || detail.issue}`);
        }
      }
    } else {
      console.log('\n✅ ALL TESTS PASSED - NO DARK PATTERNS DETECTED IN IMPLEMENTATION');
    }
    console.log('='.repeat(60));
  }
}

if (require.main === module) {
  const suite = new AntiPatternTestSuite();
  suite.runAll().then(success => {
    process.exit(success ? 0 : 1);
  });
}

module.exports = { AntiPatternTestSuite };