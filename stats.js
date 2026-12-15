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
  window.goatcounter.path = function () { return location.pathname || '/'; };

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
        banner('📈 Stats: this phone is NOT counted');
      } else {
        localStorage.removeItem('skipgc');
        banner('📈 Stats: this phone IS counted again');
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
})();
