/* ============================================================================
   stats.js — private visitor counter (GoatCounter) for Gavin only
   ----------------------------------------------------------------------------
   WHY: 15 Dec 2026, Gavin: "Is there a way to see how many people are active on
   duffs way just for me?" -> "Apply to duffs way and shift engine".
   GitHub Pages keeps no visitor numbers, so each page view is sent to Gavin's
   free GoatCounter site https://duffsway.goatcounter.com (his login only; the
   app shows no numbers to anyone). GoatCounter uses no cookies and stores no
   personal details: it counts views, browser/phone type, screen size, country.

   The same file sits in BOTH repos (gjd1281/duff and gjd1281/shift-engine). Both
   apps feed the one GoatCounter site; the dashboard splits them by path:
     /Duff/          = Duffs Way
     /shift-engine/  = Shift Engine
   (type the path into "Filter paths" on the dashboard to see one app only).

   HOW IT LOADS (index.html):
     <script src="stats.js" data-title="<css selector of the app's title>"></script>
     <script data-goatcounter="https://duffsway.goatcounter.com/count"
             async src="//gc.zgo.at/count.js"></script>
   This file must run BEFORE count.js: count.js reads window.goatcounter when it
   starts (checked in GoatCounter's own count.js source, 15 Dec 2026).

   15 Dec 2026 10:15, Gavin: "Do all" (the 5 next ideas) -> section 3 below also
   counts TAPS on chosen buttons as GoatCounter "events", so the dashboard shows
   which tabs get used and how many tap "Send to a mate" / "Unlock". Each app
   lists its own buttons in a data-events attribute on the stats.js tag:
     data-events='{"#mR":"duff-tab-racing", ".gr-share":"se-send-to-mate"}'
     (CSS selector -> event name shown on the dashboard)

   15 Dec 2026 10:20, Gavin: "Yes do for Duffsway and shift engine for me to see"
   -> section 4: a private 📈 STATS panel INSIDE both apps, only on a phone that
   has the 5-tap switch on (= Gavin's phone). Numbers come from GoatCounter's
   visitor-count address, which needs the GoatCounter setting
   "Allow adding visitor counts on your website" switched on.

   15 Dec 2026 10:41, Gavin: "Do 1,2,3" -> section 5: Shift Engine first-use and
   paid funnel events (only where the tag has data-funnel="shift-engine").
   Campaign links (idea 1) need no code: GoatCounter reads ?utm_source= /
   ?utm_campaign= from the address itself (hit.go), and count.js sends it.
   ========================================================================== */
(function () {
  'use strict';

  /* ---- 1. Count the page, not the version tag ---------------------------
     GoatCounter's default path is pathname + ?query. Duffs Way reloads itself
     at "?v=<version>" after every push (home.js self-update), which would split
     one page into a new row per version. A path FUNCTION overrides that: we
     send the plain path only (e.g. "/Duff/"). Shift Engine's shared-roster links
     use "#r=…", which is never sent anyway (hash isn't part of the path). */
  window.goatcounter = window.goatcounter || {};
  // 17 Dec 2026, Gavin: "Fix" -> also drop a trailing "index.html". Shift Engine's
  // Home Screen icon opens /shift-engine/index.html (manifest start_url), so those
  // opens were counted on a separate row and the panel showed 0 visitors.
  window.goatcounter.path = function () { return (location.pathname || '/').replace(/index\.html$/, ''); };

  /* ---- 2. Hidden "don't count my phone" switch ---------------------------
     So Gavin's own opens don't pad the numbers. Tap the app's TITLE 5 times
     within 3 seconds -> this phone stops being counted (tap 5 again to undo).
     Hidden on purpose: mates never see a stats switch.
     It sets GoatCounter's own key: localStorage "skipgc" = "t" — count.js skips
     the count when it sees that (same key as GoatCounter's #toggle-goatcounter,
     which can't be used in a Home Screen app because there's no address bar).
     Per phone AND per app: a Home Screen app keeps its own storage, so do it
     once in each app. */
  var me = document.currentScript;
  var sel = (me && me.getAttribute('data-title')) || 'h1';
  var taps = [];

  function counted() {
    try { return localStorage.getItem('skipgc') !== 't'; } catch (e) { return true; }
  }

  // Small banner at the top for 3 seconds (own element: no dependence on the app's toast)
  function banner(text) {
    var b = document.createElement('div');
    b.textContent = text;
    b.style.cssText = 'position:fixed;left:50%;top:calc(env(safe-area-inset-top,0px) + 12px);' +
      'transform:translateX(-50%);z-index:100000;background:#111;color:#fff;font:600 14px/1.3 ' +
      'system-ui,-apple-system,sans-serif;padding:10px 14px;border-radius:10px;' +
      'box-shadow:0 4px 18px rgba(0,0,0,.5);max-width:88vw;text-align:center';
    document.body.appendChild(b);
    setTimeout(function () { if (b.parentNode) b.parentNode.removeChild(b); }, 3000);
  }

  // One tap listener on the whole page (capture), so it works even if the
  // title is redrawn later. Only taps inside the title count.
  document.addEventListener('click', function (e) {
    var t = e.target && e.target.closest ? e.target.closest(sel) : null;
    if (!t) return;
    var now = Date.now();
    taps = taps.filter(function (x) { return now - x < 3000; });
    taps.push(now);
    if (taps.length < 5) return;
    taps = [];
    try {
      if (counted()) {
        localStorage.setItem('skipgc', 't');
        banner('📈 Stats: this phone is NOT counted. Tap the 📈 button to see visitors.');
        statsButton();
      } else {
        localStorage.removeItem('skipgc');
        banner('📈 Stats: this phone IS counted again (📈 button hidden)');
        statsButton();
      }
    } catch (err) {
      banner('📈 Stats switch not available on this phone');
    }
  }, true);

  /* ---- 3. Count taps on chosen buttons as events -------------------------
     WHY: "Do all" (15 Dec 2026) — tabs used in Duffs Way; "Send to a mate" and
     Unlock taps in Shift Engine; "Open Shift Engine" taps on the launch page.
     One delegated listener (capture) on the page, so buttons that are drawn
     later by other scripts (growth.js, paywall.js) are still caught.
     goatcounter.count() runs the same skip check as page views, so a phone
     switched off with the 5-tap switch sends no events either.
     Only the event NAME is sent (e.g. "se-unlock-buy"), never anything typed. */
  var events = {};
  try { events = JSON.parse((me && me.getAttribute('data-events')) || '{}'); } catch (e) { events = {}; }
  var selectors = Object.keys(events);
  if (selectors.length) {
    document.addEventListener('click', function (e) {
      if (!e.target || !e.target.closest) return;
      for (var i = 0; i < selectors.length; i++) {
        if (!e.target.closest(selectors[i])) continue;
        // count.js loads async: if it isn't there yet the tap simply isn't counted
        if (window.goatcounter && typeof window.goatcounter.count === 'function') {
          window.goatcounter.count({ path: events[selectors[i]], title: events[selectors[i]], event: true });
        }
        return;   // one event per tap
      }
    }, true);
  }

  /* ---- 4. Private 📈 STATS panel (Gavin's phone only) --------------------
     WHY: 15 Dec 2026, Gavin: "So shows on my app?" -> "Yes do for Duffsway and
     shift engine for me to see". Same panel in BOTH apps, showing BOTH apps.
     WHO SEES IT: only a phone with the 5-tap switch on (skipgc = "t"), i.e. the
     phone that isn't counted. Mates' phones never get the button.
     WHERE NUMBERS COME FROM: GoatCounter's public visitor-count address
       https://duffsway.goatcounter.com/counter/<path>.json?start=week|month
     Answer looks like {"count_unique":"12","count":"12"} (checked in
     GoatCounter's source, handlers/vcounter.go, 15 Dec 2026). Facts from that
     source that shape this panel:
       - it only works with "Allow adding visitor counts on your website" ON
         in GoatCounter Settings; otherwise the answer is 403 -> we say so;
       - a path with no visits yet answers 404 with count 0 -> we show 0;
       - GoatCounter CACHES each number for up to 4 hours, so these numbers can
         lag the live dashboard -> the panel says so and links the dashboard;
       - numbers come formatted ("1,234") -> we strip everything but digits.
     Only fetched when the panel is opened (no background fetching). */
  var DASH = 'https://duffsway.goatcounter.com';
  // A row may list several paths: their counts are added up. The /index.html ones
  // hold the opens counted before the 17 Dec fix above (nothing new lands there).
  // No "both apps" row: GoatCounter's TOTAL mixes button taps in with visitors.
  var ROWS = [            // [label, GoatCounter path or list of paths, unit word]
    ['Duffs Way', ['/Duff/', '/Duff/index.html'], 'visitors'],
    ['Shift Engine', ['/shift-engine/', '/shift-engine/index.html'], 'visitors'],
    ['Shift Engine launch page', '/shift-engine/get/', 'visitors'],
    ['Duffs Way: Home tab', 'duff-tab-home', 'taps'],
    ['Duffs Way: Racing tab', 'duff-tab-racing', 'taps'],
    ['Duffs Way: NRL tab', 'duff-tab-nrl', 'taps'],
    ['Duffs Way: Log tab', 'duff-tab-log', 'taps'],
    ['Shift Engine: Send to a mate', 'se-send-to-mate', 'taps'],
    ['Shift Engine: Unlock (buy)', 'se-unlock-buy', 'taps'],
    ['Launch page: Open app', 'get-open-app', 'taps'],
    // Shift Engine first use (section 5) — once per phone
    ['SE: new phones', 'se-new-phone', 'phones'],
    ['SE: made it their own (first save)', 'se-first-save', 'phones'],
    ['SE: opened a mate\'s shared roster', 'se-shared-roster-view', 'opens'],
    ['SE: opened setup (Edit)', 'se-setup-opened', 'taps'],
    ['SE: finished setup', 'se-setup-finished', 'taps'],
    // Shift Engine paid funnel (section 5)
    ['SE: trial-over lock screen', 'se-trial-lock-shown', 'opens'],
    ['SE: unlocked with a code', 'se-code-unlocked', 'phones']
  ];
  var btn = null;

  function esc(t) { return String(t).replace(/[&<>"]/g, function (c) { return {'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]; }); }

  // One number: resolves to a whole number, or a word for the problem
  function getCount(path, start) {
    var url = DASH + '/counter/' + encodeURIComponent(path) + '.json?start=' + start + '&t=' + Date.now();
    return fetch(url, { cache: 'no-store' }).then(function (r) {
      if (r.status === 403) return 'OFF';                       // setting not switched on
      if (!r.ok && r.status !== 404) return 'ERR';
      return r.json().then(function (j) {
        var n = parseInt(String(j.count_unique || j.count || '0').replace(/[^0-9]/g, ''), 10);
        return isNaN(n) ? 0 : n;
      });
    }).catch(function () { return 'ERR'; });
  }

  // One row: adds up its paths. If any path fails, show the problem, not a part-total.
  function getRow(paths, start) {
    return Promise.all([].concat(paths).map(function (p) { return getCount(p, start); })).then(function (ns) {
      if (ns.indexOf('OFF') > -1) return 'OFF';
      if (ns.indexOf('ERR') > -1) return 'ERR';
      return ns.reduce(function (a, b) { return a + b; }, 0);
    });
  }

  function openPanel() {
    var old = document.getElementById('gcStats');
    if (old) { old.parentNode.removeChild(old); return; }       // tap 📈 again = close
    var p = document.createElement('div');
    p.id = 'gcStats';
    p.setAttribute('data-emo', '');                              // Duffs Way Day mode: keep true colours
    p.style.cssText = 'position:fixed;left:10px;right:10px;top:calc(env(safe-area-inset-top,0px) + 10px);' +
      'bottom:calc(env(safe-area-inset-bottom,0px) + 10px);z-index:100001;background:#0f1115;color:#fff;' +
      'border:1px solid #2c3340;border-radius:14px;box-shadow:0 10px 40px rgba(0,0,0,.6);overflow:auto;' +
      '-webkit-overflow-scrolling:touch;font:14px/1.35 system-ui,-apple-system,sans-serif;padding:14px';
    var rows = ROWS.map(function (r, i) {
      return '<tr' + ((i === 3 || i === 10 || i === 15) ? ' style="border-top:1px solid #2c3340"' : '') + '><td style="padding:7px 4px">' + esc(r[0]) +
        '<div style="color:#8a93a3;font-size:11px">' + esc(r[2]) + '</div></td>' +
        '<td data-k="' + i + '-week" style="text-align:right;padding:7px 4px;font-weight:700">…</td>' +
        '<td data-k="' + i + '-month" style="text-align:right;padding:7px 4px;font-weight:700">…</td></tr>';
    }).join('');
    p.innerHTML =
      '<div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:8px">' +
        '<b style="font-size:17px">📈 Stats · only you see this</b>' +
        '<button type="button" data-x style="background:#2c3340;color:#fff;border:0;border-radius:8px;padding:8px 12px;font:600 14px system-ui">Close</button></div>' +
      '<div id="gcMsg" style="color:#ffcc66;font-size:13px;margin-bottom:6px"></div>' +
      '<table style="width:100%;border-collapse:collapse"><tr style="color:#8a93a3;font-size:12px">' +
        '<td></td><td style="text-align:right;padding:0 4px">7 days</td><td style="text-align:right;padding:0 4px">30 days</td></tr>' + rows + '</table>' +
      '<p style="color:#8a93a3;font-size:12px;margin:10px 0">Numbers can be up to 4 hours behind. Live numbers, times and places are on the dashboard.</p>' +
      '<a href="' + DASH + '" target="_blank" rel="noopener" style="display:block;text-align:center;background:#1f6feb;color:#fff;' +
        'text-decoration:none;border-radius:10px;padding:12px;font-weight:700">Open full dashboard ↗</a>';
    document.body.appendChild(p);
    p.querySelector('[data-x]').addEventListener('click', function () { p.parentNode && p.parentNode.removeChild(p); });

    var off = false, err = false;
    ROWS.forEach(function (r, i) {
      ['week', 'month'].forEach(function (start) {
        getRow(r[1], start).then(function (n) {
          var cell = p.querySelector('[data-k="' + i + '-' + start + '"]');
          if (n === 'OFF') { off = true; if (cell) cell.textContent = '–'; }
          else if (n === 'ERR') { err = true; if (cell) cell.textContent = '?'; }
          // The empty <span> is on purpose: Shift Engine's wheeldates.js labels every
          // element whose ONLY content is a number 1-31 as a roster date (it stamped
          // "SAT 9" / "MON 21" in testing, 15 Dec). A cell with a child element isn't
          // a "leaf", so wheeldates.js leaves it alone. Don't remove the span.
          else if (cell) cell.innerHTML = esc(n.toLocaleString('en-AU')) + '<span></span>';
          var m = p.querySelector('#gcMsg');
          if (m) m.textContent = off ? 'Numbers are switched off: in GoatCounter tap Settings, tick "Allow adding visitor counts on your website", then Save.'
                               : (err ? 'Couldn\'t reach GoatCounter for some numbers (no signal?). Close and reopen to try again.' : '');
        });
      });
    });
  }

  // Show or hide the round 📈 button to match the switch (called on load and on every switch change)
  function statsButton() {
    var want = !counted();
    if (want && !btn) {
      btn = document.createElement('button');
      btn.type = 'button';
      btn.textContent = '📈';
      btn.setAttribute('aria-label', 'Visitor stats');
      btn.setAttribute('data-emo', '');
      // Right side, above the apps' bottom bars (Duffs Way's sits at the very bottom)
      btn.style.cssText = 'position:fixed;right:12px;bottom:calc(env(safe-area-inset-bottom,0px) + 96px);z-index:100000;' +
        'width:46px;height:46px;border-radius:50%;border:1px solid #2c3340;background:#0f1115;color:#fff;font-size:22px;' +
        'box-shadow:0 4px 16px rgba(0,0,0,.5);padding:0';
      btn.addEventListener('click', openPanel);
      document.body.appendChild(btn);
    } else if (!want && btn) {
      btn.parentNode && btn.parentNode.removeChild(btn);
      btn = null;
      var pnl = document.getElementById('gcStats');
      if (pnl) pnl.parentNode.removeChild(pnl);
    }
  }
  if (document.body) statsButton(); else document.addEventListener('DOMContentLoaded', statsButton);

  /* ---- 5. Shift Engine first-use + paid funnel ---------------------------
     WHY: 15 Dec 2026, Gavin: "Do 1,2,3" (2 = where new users drop out,
     3 = trial-over -> tapped Unlock -> actually unlocked).
     NOTE: new users do NOT see the 5-step setup any more — index.html goes
     "straight into a working roster — no questions up front" and setup only
     opens from the Edit button. So the first-use path measured is:
       se-new-phone       a phone opens Shift Engine with nothing saved (once per phone)
       se-first-save      that phone later has saved data = made it their own (once)
       se-shared-roster-view  someone opened a mate's shared roster link (#r=…)
       se-setup-opened    Edit tapped (#editBtn)      se-setup-finished  "Open my roster" (#sDone)
     Paid funnel:
       se-trial-lock-shown  the trial-over lock card (.pw-over) is on screen at open
       se-unlock-buy        Unlock button tap (section 3, already live)
       se-code-unlocked     the phone becomes unlocked (paywall.js key appears, once)
     Only on a tag with data-funnel="shift-engine". Storage keys read here are the
     app's own: 'ultimate-shift-engine.v1' (settings), '.pro' (unlock).
     "Once per phone" uses our own flag 'gcOnce:<event>' so a reopen doesn't recount. */
  if (me && me.getAttribute('data-funnel') === 'shift-engine') {
    var DATA_KEY = 'ultimate-shift-engine.v1', PRO_KEY = 'ultimate-shift-engine.pro';
    function has(k) { try { return !!localStorage.getItem(k); } catch (e) { return false; } }

    // Send an event as soon as count.js has loaded (it loads async; give up after ~15 s)
    function gcEvent(name, once) {
      if (once) {
        try { if (localStorage.getItem('gcOnce:' + name)) return; } catch (e) {}
      }
      var tries = 0;
      (function go() {
        if (window.goatcounter && typeof window.goatcounter.count === 'function') {
          window.goatcounter.count({ path: name, title: name, event: true });
          if (once) { try { localStorage.setItem('gcOnce:' + name, '1'); } catch (e) {} }
        } else if (++tries < 30) setTimeout(go, 500);
      })();
    }

    // Edit / finish setup taps (delegated, like section 3)
    document.addEventListener('click', function (e) {
      if (!e.target || !e.target.closest) return;
      if (e.target.closest('#editBtn')) gcEvent('se-setup-opened');
      else if (e.target.closest('#sDone')) gcEvent('se-setup-finished');
    }, true);

    var hadData = has(DATA_KEY), hadPro = has(PRO_KEY);
    function onOpen() {
      var viewing = document.body && document.body.classList.contains('viewmode');
      if (viewing) gcEvent('se-shared-roster-view');
      else if (!hadData) gcEvent('se-new-phone', true);
      if (document.querySelector('.pw-over')) gcEvent('se-trial-lock-shown');
      // Watch for the first save / an unlock while the app is open: one tiny
      // localStorage read every 5 s, stopping once both are known (max 30 min).
      if (hadData && hadPro) return;
      var n = 0, t = setInterval(function () {
        if (!hadData && has(DATA_KEY) && !viewing) { hadData = true; gcEvent('se-first-save', true); }
        if (!hadPro && has(PRO_KEY)) { hadPro = true; gcEvent('se-code-unlocked', true); }
        if ((hadData && hadPro) || ++n > 360) clearInterval(t);
      }, 5000);
    }
    if (document.readyState === 'complete') onOpen(); else window.addEventListener('load', onOpen);
  }
})();
