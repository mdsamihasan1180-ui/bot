"use strict";
const tg = window.Telegram && window.Telegram.WebApp;
const session = new URLSearchParams(location.search).get("s") || "";
const $ = (id) => document.getElementById(id);
const TEXT = {
  bn: { close: "বিজ্ঞাপন বন্ধ করুন", retry: "আবার চেষ্টা", cont: "চালিয়ে যান", loading: "বিজ্ঞাপন লোড হচ্ছে…",
        none: "এই মুহূর্তে কোনো বিজ্ঞাপন নেই।", sec: "সেকেন্ড", ready: "এখন বন্ধ করতে পারেন", visit: "দেখুন",
        expired: "সেশনটি আর বৈধ নয়। বটে ফিরে আবার চেষ্টা করুন।", thanks: "বিজ্ঞাপন সহযোগিতার জন্য ধন্যবাদ।" },
  en: { close: "Close Ad", retry: "Retry", cont: "Continue", loading: "Loading ad…",
        none: "No ad is available right now.", sec: "seconds", ready: "You can close now", visit: "Visit",
        expired: "This session is no longer valid. Return to the bot and try again.", thanks: "Thanks for supporting us." },
};
let lang = "bn", seconds = 10, timer = null, controller = null, clickUrl = "", watchdog = null;

function api(path, extra) {
  return fetch("/api/" + path, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(Object.assign({ initData: tg ? tg.initData : "", session }, extra)),
  });
}

function say(title, text) { $("title").textContent = title; $("text").textContent = text; }

function labels() {
  document.documentElement.lang = lang;
  $("close").textContent = TEXT[lang].close;
  $("retry").textContent = TEXT[lang].retry;
  $("continue").textContent = TEXT[lang].cont;
}

function startCountdown() {
  if (timer) return;
  // The server timestamps "shown" and re-checks the elapsed time on close.
  api("event", { kind: "shown" }).catch(() => {});
  const started = Date.now();
  const tick = () => {
    const passed = (Date.now() - started) / 1000;
    const left = Math.max(0, Math.ceil(seconds - passed));
    $("fill").style.width = Math.min(100, (passed / seconds) * 100) + "%";
    $("timer").textContent = left ? left + " " + TEXT[lang].sec : TEXT[lang].ready;
    if (!left) { clearInterval(timer); $("close").disabled = false; }
  };
  timer = setInterval(tick, 200);
  tick();
}

function unavailable() {
  if (timer) return;
  say("LiveProBot", TEXT[lang].none);
  $("timer").textContent = "";
  $("close").hidden = true;
  $("retry").hidden = false;
  $("continue").hidden = false;
}

async function finish(outcome) {
  $("close").disabled = true;
  try {
    const res = await api("complete", { outcome });
    if (res.ok) { if (tg) tg.close(); return; }
    const data = await res.json();
    if (data.error === "too_early") { setTimeout(() => { $("close").disabled = false; }, 1000); return; }
    say("LiveProBot", TEXT[lang].expired);
  } catch (e) {
    $("close").disabled = false;
    $("continue").disabled = false;
  }
}

function loadScript(src) {
  return new Promise((resolve, reject) => {
    if (window.Adsgram) return resolve();
    const el = document.createElement("script");
    el.src = src; el.onload = resolve;
    el.onerror = () => { el.remove(); reject(new Error("sdk")); };
    document.head.appendChild(el);
  });
}

async function showAdsgram(cfg) {
  await loadScript(cfg.sdk);
  if (!controller) {
    controller = window.Adsgram.init({ blockId: cfg.blockId });
    // The provider draws its own ad and records impressions and clicks.
    controller.addEventListener("onStart", () => {
      say("LiveProBot", TEXT[lang].thanks);
      startCountdown();
    });
  }
  try {
    await controller.show();
    startCountdown(); // no-op if onStart already started it
  } catch (e) {
    if (!timer) unavailable();
  }
}

function showCreative(c) {
  say(c.title || "", c.text || "");
  clickUrl = c.click_url || "";
  $("visit").hidden = !clickUrl;
  $("visit").textContent = c.button_text || TEXT[lang].visit;
  const visible = () => { startCountdown(); api("event", { kind: "impression" }).catch(() => {}); };
  if (c.image_url) {
    const img = $("image");
    img.onload = () => { img.hidden = false; visible(); };
    img.onerror = () => { if (c.title || c.text) visible(); else unavailable(); };
    img.src = c.image_url;
  } else {
    visible();
  }
}

async function load() {
  $("retry").hidden = $("continue").hidden = true;
  $("close").hidden = false;
  say("LiveProBot", TEXT[lang].loading);
  try {
    const res = await api("ad");
    if (!res.ok) { say("LiveProBot", TEXT[lang].expired); $("close").hidden = true; return; }
    const cfg = await res.json();
    lang = cfg.lang === "en" ? "en" : "bn";
    seconds = cfg.seconds;
    labels();
    if (cfg.done) { say("LiveProBot", TEXT[lang].expired); return; }
    say("LiveProBot", TEXT[lang].loading);
    // Never leave the user stuck if the SDK or an image hangs.
    clearTimeout(watchdog);
    watchdog = setTimeout(() => { if (!timer) unavailable(); }, 15000);
    if (cfg.provider === "adsgram") await showAdsgram(cfg);
    else if (cfg.creative) showCreative(cfg.creative);
    else unavailable();
  } catch (e) {
    unavailable();
  }
}

$("close").addEventListener("click", () => finish("watched"));
$("continue").addEventListener("click", () => finish("noad"));
$("retry").addEventListener("click", load);
$("visit").addEventListener("click", () => {
  api("event", { kind: "click" }).catch(() => {});
  if (tg) tg.openLink(clickUrl); else window.open(clickUrl, "_blank", "noopener");
});
if (tg) { tg.ready(); tg.expand(); }
labels();
load();
