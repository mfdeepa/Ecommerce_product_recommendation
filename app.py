"""
app.py - Flask web application for Ebuss Product Recommendation System.

The HTML template is embedded directly in this file via _HTML_TEMPLATE and
rendered with render_template_string — no separate template file is required.

Routes:
    GET  /          -> landing page with username input form
    POST /recommend -> run the recommendation pipeline and display results
    GET  /users     -> JSON list of all valid usernames (for autocomplete)
    GET  /health    -> health-check endpoint
"""

import os

from flask import Flask, render_template_string, request, jsonify
from model import get_recommendations, get_all_users, get_best_engine

app = Flask(__name__)
app.secret_key = os.environ.get('SECRET_KEY', 'ebuss-recommendation-secret-key-2024')

# Compute once at startup — get_best_engine() is deterministic
_, ENGINE_LABEL = get_best_engine()

# ---------------------------------------------------------------------------
# Embedded HTML Template
# ---------------------------------------------------------------------------
_HTML_TEMPLATE = """<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8"/>
  <meta name="viewport" content="width=device-width, initial-scale=1.0"/>
  <title>eBuss — Smart Product Recommendations</title>
  <link rel="preconnect" href="https://fonts.googleapis.com">
  <link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap" rel="stylesheet">
  <script src="https://cdn.jsdelivr.net/npm/chart.js@4.4.0/dist/chart.umd.min.js"></script>
  <style>
/* ── Reset & Variables ─────────────────────────────────────── */
*, *::before, *::after { box-sizing: border-box; margin: 0; padding: 0; }

:root {
  --primary:   #f97316;
  --primary-d: #ea6f10;
  --primary-l: #fff7ed;
  --accent:    #7c3aed;
  --accent-l:  #ede9fe;
  --bg:        #f8fafc;
  --surface:   #ffffff;
  --border:    #e2e8f0;
  --text:      #1e293b;
  --muted:     #64748b;
  --green:     #22c55e;
  --yellow:    #f59e0b;
  --red:       #ef4444;
  --shadow-sm: 0 1px 3px rgba(0,0,0,.08);
  --shadow-md: 0 4px 16px rgba(0,0,0,.10);
  --shadow-lg: 0 10px 40px rgba(0,0,0,.12);
  --radius:    14px;
  --radius-sm: 8px;
}

html { font-size: 15px; scroll-behavior: smooth; }

body {
  font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif;
  background: var(--bg);
  color: var(--text);
  min-height: 100vh;
  display: flex;
  flex-direction: column;
  overflow-x: hidden;
}
/* Home-page-only: lock viewport to exactly one screen, no scroll */
body.home-page {
  height: 100vh;
  overflow: hidden;
}

/* ── Header ───────────────────────────────────────────────── */
.header {
  background: var(--surface);
  border-bottom: 1px solid var(--border);
  position: sticky;
  top: 0;
  z-index: 100;
  box-shadow: var(--shadow-sm);
}
.header-inner {
  max-width: 1400px;
  margin: 0 auto;
  padding: .7rem 1.5rem;
  display: flex;
  align-items: center;
  gap: 1rem;
}
.logo-wrap {
  display: flex;
  align-items: center;
  gap: .5rem;
  text-decoration: none;
  flex-shrink: 0;
}
.logo-box {
  width: 36px; height: 36px;
  background: var(--primary);
  border-radius: 8px;
  display: flex; align-items: center; justify-content: center;
  font-size: 1.3rem; font-weight: 900; color: #fff; font-style: italic;
}
.logo-text {
  font-size: 1.35rem; font-weight: 800; color: var(--text); letter-spacing: -.4px;
}
.header-tagline {
  font-size: .78rem;
  color: var(--muted);
  font-weight: 500;
  letter-spacing: .2px;
  padding-left: .6rem;
  border-left: 1.5px solid var(--border);
}
.header-center { margin: 0 auto; }
.header-right {
  display: flex; align-items: center; gap: .75rem; flex-shrink: 0;
}
.header-name-wrap {
  display: flex; flex-direction: column; align-items: flex-end; gap: 1px;
}
.name-label { font-size: .85rem; font-weight: 700; color: var(--text); }
.batch-label {
  font-size: .7rem; color: var(--muted);
  background: var(--primary-l); padding: 1px 8px; border-radius: 99px;
}
.info-icon {
  width: 22px; height: 22px; color: var(--muted); cursor: pointer; flex-shrink: 0;
}

/* ── Theme Picker ─────────────────────────────────────────── */
.theme-picker-wrap { position: relative; }
.theme-icon-btn {
  height: 32px; padding: 0 .9rem;
  border-radius: 99px;
  border: 1.5px solid var(--primary);
  background: var(--primary-l);
  color: var(--primary);
  cursor: pointer;
  display: flex; align-items: center; gap: .35rem;
  transition: background .2s, box-shadow .2s;
  font-family: inherit;
  font-size: .78rem; font-weight: 700;
}
.theme-icon-btn:hover { background: var(--primary); color: #fff; }
.theme-dropdown {
  display: none;
  position: absolute; top: calc(100% + 8px); right: 0;
  background: var(--surface); border: 1px solid var(--border);
  border-radius: var(--radius); box-shadow: var(--shadow-lg);
  padding: .9rem; min-width: 170px; z-index: 200;
}
.theme-dropdown.open { display: block; animation: fadeUp .2s ease both; }
.theme-dropdown-label {
  font-size: .7rem; font-weight: 700; color: var(--muted);
  text-transform: uppercase; letter-spacing: .5px; margin-bottom: .55rem;
}
.theme-swatches { display: flex; flex-direction: column; gap: .35rem; }
.theme-btn {
  display: flex; align-items: center; gap: .5rem;
  width: 100%; padding: .4rem .55rem;
  border: 1.5px solid transparent; border-radius: var(--radius-sm);
  background: transparent; cursor: pointer;
  transition: background .15s, border-color .15s; font-family: inherit;
}
.theme-btn:hover { background: var(--bg); }
.theme-btn.active { border-color: var(--primary); background: var(--primary-l); }
.theme-dot { width: 14px; height: 14px; border-radius: 50%; flex-shrink: 0; display: block; }
.theme-name { font-size: .8rem; font-weight: 600; color: var(--text); }

/* ── Main wrapper ─────────────────────────────────────────── */
.main {
  flex: 1;
  max-width: 1400px;
  margin: 0 auto;
  padding: .9rem 1rem .5rem;
  width: 100%;
}

/* ── 3-col grid ───────────────────────────────────────────── */
.page-grid {
  display: grid;
  grid-template-columns: 300px 1fr 260px;
  gap: .8rem;
  align-items: start;
}
@media (max-width: 1100px) {
  .page-grid { grid-template-columns: 300px 1fr; }
  .right-col { display: none; }
}
@media (max-width: 700px) {
  .page-grid { grid-template-columns: 1fr; }
}

/* ── Card base ────────────────────────────────────────────── */
.card {
  background: var(--surface);
  border: 1px solid var(--border);
  border-radius: var(--radius);
  box-shadow: var(--shadow-sm);
}

/* ── Left column ──────────────────────────────────────────── */
.left-col { display: flex; flex-direction: column; gap: .7rem; }

/* Hero card */
.hero-card {
  padding: 1.1rem 1.1rem 1rem;
  position: relative;
  overflow: hidden;
}
.hero-greeting {
  font-size: .78rem; color: var(--muted); font-weight: 500; margin-bottom: .22rem;
}
.hero-title1 {
  font-size: 1.35rem; font-weight: 800; color: var(--text);
  line-height: 1.2; margin-bottom: .08rem;
}
.hero-title2 {
  font-size: 1.35rem; font-weight: 800; line-height: 1.2;
  background: linear-gradient(135deg, var(--primary), var(--accent));
  -webkit-background-clip: text; -webkit-text-fill-color: transparent;
  margin-bottom: .5rem;
}
.hero-sub {
  font-size: .77rem; color: var(--muted); line-height: 1.55; margin-bottom: .7rem;
}
.hero-checks { display: flex; flex-direction: column; gap: .32rem; }
.hero-check {
  display: flex; align-items: flex-start; gap: .38rem;
  font-size: .74rem; color: var(--text); line-height: 1.4;
}
.check-icon {
  width: 15px; height: 15px; border-radius: 50%; background: #dcfce7;
  color: #15803d; font-size: .58rem; display: flex; align-items: center;
  justify-content: center; flex-shrink: 0; margin-top: 1px; font-weight: 700;
}
.hero-bag {
  position: absolute; right: .9rem; top: .9rem;
  font-size: 2.8rem; opacity: .15; line-height: 1;
}

/* Login card */
.login-card { padding: 1.1rem; }
.login-heading {
  font-size: .95rem; font-weight: 800; color: var(--text); margin-bottom: .2rem;
}
.login-sub { font-size: .74rem; color: var(--muted); margin-bottom: .8rem; line-height: 1.5; }
.input-wrap { position: relative; display: flex; align-items: center; margin-bottom: .65rem; }
.input-icon {
  position: absolute; left: .7rem;
  width: 15px; height: 15px; color: var(--muted); pointer-events: none;
}
.input-wrap input {
  width: 100%;
  padding: .62rem .7rem .62rem 2.2rem;
  border: 1.5px solid var(--border);
  border-radius: var(--radius-sm);
  font-size: .84rem; font-family: inherit; color: var(--text);
  background: var(--bg); outline: none;
  transition: border-color .2s, box-shadow .2s;
}
.input-wrap input:focus {
  border-color: var(--primary);
  box-shadow: 0 0 0 3px rgba(249,115,22,.15);
  background: var(--surface);
}
.btn-primary {
  display: flex; align-items: center; justify-content: center; gap: .45rem;
  width: 100%; padding: .68rem 1rem;
  background: var(--primary); color: #fff;
  border: none; border-radius: var(--radius-sm);
  font-size: .8rem; font-weight: 700; font-family: inherit;
  cursor: pointer; letter-spacing: .35px;
  transition: background .2s, transform .1s, box-shadow .2s;
  box-shadow: 0 4px 12px rgba(249,115,22,.35);
}
.btn-primary:hover { background: var(--primary-d); box-shadow: 0 6px 18px rgba(249,115,22,.45); }
.btn-primary:active { transform: scale(.98); }
.login-hint {
  font-size: .7rem; color: var(--muted); text-align: center; margin-top: .55rem;
}
.login-hint a { color: var(--primary); text-decoration: none; }
.login-hint a:hover { text-decoration: underline; }
.alert {
  display: flex; align-items: flex-start; gap: .5rem;
  padding: .6rem .75rem; border-radius: var(--radius-sm);
  font-size: .78rem; margin-top: .6rem;
}
.alert-error { background: #fef2f2; border: 1px solid #fecaca; color: #b91c1c; }
.alert svg { width: 14px; height: 14px; flex-shrink: 0; margin-top: 1px; }
.hidden { display: none !important; }
.spin { animation: rotate 1s linear infinite; }
@keyframes rotate { to { transform: rotate(360deg); } }

/* Categories card */
.cat-card { padding: 1rem 1.1rem; }
.cat-card-title { font-size: .9rem; font-weight: 800; color: var(--text); margin-bottom: .15rem; }
.cat-card-sub { font-size: .73rem; color: var(--muted); margin-bottom: .75rem; }
.cat-grid {
  display: grid; grid-template-columns: 1fr 1fr; gap: .45rem; margin-bottom: .7rem;
}
.cat-item {
  display: flex; flex-direction: column; align-items: center;
  gap: .28rem; padding: .5rem .3rem;
  border-radius: var(--radius-sm); cursor: pointer;
  transition: background .15s;
}
.cat-item:hover { background: var(--bg); }
.cat-icon-circle {
  width: 36px; height: 36px; border-radius: 50%;
  display: flex; align-items: center; justify-content: center;
  font-size: 1.15rem; flex-shrink: 0;
}
.cat-label { font-size: .68rem; font-weight: 600; color: var(--text); text-align: center; }
.cat-explore {
  text-align: center; padding-top: .4rem; border-top: 1px solid var(--border);
}
.cat-explore a {
  font-size: .75rem; color: var(--primary); font-weight: 600;
  text-decoration: none; display: inline-flex; align-items: center; gap: .28rem;
}
.cat-explore a:hover { text-decoration: underline; }

/* ── Center column ────────────────────────────────────────── */
.center-col { display: flex; flex-direction: column; gap: .7rem; }

/* Hero banner */
.hero-banner {
  background: linear-gradient(135deg, #ede9fe 0%, #f3e8ff 40%, #fdf4ff 100%);
  border-radius: var(--radius);
  border: 1px solid #ddd6fe;
  padding: 1.25rem 1.4rem;
  display: flex; align-items: center; justify-content: space-between; gap: 1rem;
}
.banner-left { flex: 1; }
.banner-title1 {
  font-size: 1.65rem; font-weight: 800; color: var(--text); line-height: 1.15;
}
.banner-title2 {
  font-size: 1.65rem; font-weight: 800; line-height: 1.15; margin-bottom: .45rem;
  color: #e11d48;
}
.banner-sub { font-size: .8rem; color: var(--muted); line-height: 1.6; max-width: 310px; }
.banner-right {
  font-size: 4rem; line-height: 1; text-align: center; flex-shrink: 0;
  filter: drop-shadow(0 4px 12px rgba(0,0,0,.15));
}

/* How it works */
.how-card { padding: 1.05rem 1.25rem; }
.section-heading {
  font-size: .9rem; font-weight: 800; color: var(--primary); margin-bottom: .8rem;
}
.steps-row {
  display: flex; align-items: flex-start; gap: 0;
}
.step-item {
  display: flex; flex-direction: column; align-items: center;
  flex: 1; text-align: center; gap: .35rem;
}
.step-circle {
  width: 34px; height: 34px; border-radius: 50%;
  background: #e0f2fe; color: #0369a1;
  font-size: .88rem; font-weight: 800;
  display: flex; align-items: center; justify-content: center;
  flex-shrink: 0;
}
.step-text {
  font-size: .68rem; color: var(--muted); line-height: 1.4; font-weight: 500;
}
.step-arrow {
  font-size: 1rem; color: var(--primary); font-weight: 700;
  margin-top: .5rem; flex-shrink: 0; padding: 0 .15rem;
}

/* Why better */
.why-card { padding: 1.05rem 1.25rem; }
.why-features { display: flex; gap: .55rem; }
.why-item {
  flex: 1; display: flex; flex-direction: column;
  align-items: center; gap: .35rem; text-align: center;
}
.why-icon-circle {
  width: 36px; height: 36px; border-radius: 50%;
  display: flex; align-items: center; justify-content: center;
  font-size: 1.05rem; flex-shrink: 0;
}
.why-text { font-size: .67rem; color: var(--muted); line-height: 1.4; font-weight: 500; }

/* New here banner */
.new-here-banner {
  background: linear-gradient(135deg, #fff7ed 0%, #ffedd5 50%, #fed7aa 100%);
  border: 1px solid #fed7aa;
  border-radius: var(--radius);
  padding: 1rem 1.25rem;
  display: flex; align-items: center; gap: 1rem;
}
.new-here-bag { font-size: 2.8rem; line-height: 1; flex-shrink: 0; }
.new-here-content { flex: 1; }
.new-here-title { font-size: .95rem; font-weight: 800; color: var(--text); margin-bottom: .22rem; }
.new-here-sub { font-size: .76rem; color: var(--muted); line-height: 1.5; margin-bottom: .65rem; }
.btn-outline-orange {
  display: inline-flex; align-items: center; gap: .3rem;
  padding: .42rem .85rem;
  border: 1.5px solid var(--primary);
  border-radius: var(--radius-sm);
  background: transparent; color: var(--primary);
  font-size: .78rem; font-weight: 700; font-family: inherit;
  cursor: pointer; text-decoration: none;
  transition: background .15s, color .15s;
}
.btn-outline-orange:hover { background: var(--primary); color: #fff; }

/* ── Right column ─────────────────────────────────────────── */
.right-col { display: flex; flex-direction: column; gap: .6rem; }
.stat-card {
  background: var(--surface); border: 1px solid var(--border);
  border-radius: var(--radius); padding: .78rem .88rem;
  box-shadow: var(--shadow-sm);
}
.stat-top { display: flex; align-items: center; gap: .55rem; margin-bottom: .3rem; }
.stat-icon-circle {
  width: 32px; height: 32px; border-radius: 50%;
  display: flex; align-items: center; justify-content: center;
  font-size: .95rem; flex-shrink: 0;
}
.stat-num {
  font-size: 1.3rem; font-weight: 800; line-height: 1; color: var(--text);
}
.stat-label { font-size: .72rem; font-weight: 700; color: var(--text); line-height: 1; }
.stat-sub { font-size: .62rem; color: var(--muted); margin-bottom: .4rem; }
.sparkline-wrap { height: 26px; }

/* ── Popular strip ────────────────────────────────────────── */
.popular-strip {
  background: var(--surface); border: 1px solid var(--border);
  border-radius: var(--radius); padding: .8rem 1.1rem;
  margin-top: .7rem; box-shadow: var(--shadow-sm);
}
.popular-header {
  display: flex; align-items: center; justify-content: space-between;
  margin-bottom: .65rem;
}
.popular-title { font-size: .88rem; font-weight: 800; color: var(--text); }
.popular-link {
  font-size: .73rem; color: var(--primary); font-weight: 600; text-decoration: none;
}
.popular-link:hover { text-decoration: underline; }
.popular-items { display: flex; gap: .55rem; }
.popular-item {
  flex: 1; display: flex; align-items: center; gap: .42rem;
  padding: .42rem .55rem; border: 1px solid var(--border);
  border-radius: var(--radius-sm); background: var(--bg); min-width: 0;
}
.popular-icon { font-size: 1.15rem; flex-shrink: 0; }
.popular-name {
  font-size: .7rem; font-weight: 600; color: var(--text);
  white-space: nowrap; overflow: hidden; text-overflow: ellipsis; flex: 1;
}
.pop-badge {
  font-size: .6rem; font-weight: 700; padding: 2px 6px;
  border-radius: 99px; white-space: nowrap; flex-shrink: 0;
}
.pop-orange { background: #fff7ed; color: #c2410c; }
.pop-yellow { background: #fefce8; color: #854d0e; }
.pop-blue   { background: #eff6ff; color: #1d4ed8; }
.pop-green  { background: #f0fdf4; color: #15803d; }
.pop-purple { background: #f5f3ff; color: #6d28d9; }

/* ── Footer ───────────────────────────────────────────────── */
.footer {
  text-align: center; padding: 8px 0;
  font-size: .72rem; color: var(--muted);
  border-top: 1px solid var(--border); background: var(--surface);
  margin-top: .8rem;
}

/* ── Results ──────────────────────────────────────────────── */
.results-section { animation: fadeUp .4s ease both; margin-top: .9rem; }
@keyframes fadeUp { from { opacity:0; transform:translateY(20px); } to { opacity:1; transform:none; } }
.results-header { text-align: center; margin-bottom: 2rem; }
.results-header h2 { font-size: 1.6rem; font-weight: 800; margin-bottom: .4rem; }
.user-badge {
  background: var(--primary-l); color: var(--primary);
  padding: 2px 10px; border-radius: 20px; font-size: 1.4rem;
}
.results-sub { color: var(--muted); font-size: .88rem; }
.results-engine-badge {
  display: inline-block; font-size: .72rem; font-weight: 700;
  padding: 3px 12px; border-radius: 99px; margin-bottom: .6rem;
  letter-spacing: .4px; text-transform: uppercase;
}
.badge-user  { background: #e0e7ff; color: #3730a3; }
.badge-item  { background: #fce7f3; color: #9d174d; }
.badge-svd   { background: #d1fae5; color: #065f46; }
.cards-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(280px, 1fr));
  gap: 1.1rem; margin-bottom: 2rem;
}
.product-card {
  background: var(--surface); border: 1px solid var(--border);
  border-radius: var(--radius); padding: 1.3rem;
  box-shadow: var(--shadow-sm); display: flex; gap: .9rem;
  animation: fadeUp .4s ease both;
  transition: box-shadow .2s, transform .2s;
}
.product-card:hover { box-shadow: var(--shadow-lg); transform: translateY(-3px); }
.rank-badge { font-size: 1.7rem; flex-shrink: 0; width: 40px; text-align: center; line-height: 1; padding-top: 2px; }
.product-info { flex: 1; min-width: 0; }
.product-name {
  font-size: .9rem; font-weight: 700; color: var(--text);
  margin-bottom: .65rem; line-height: 1.4; overflow: hidden;
  display: -webkit-box; -webkit-line-clamp: 2; -webkit-box-orient: vertical;
}
.sentiment-bar-wrap { margin-bottom: .55rem; }
.sentiment-bar-label { display: flex; justify-content: space-between; font-size: .75rem; color: var(--muted); margin-bottom: .25rem; }
.sentiment-bar-label strong { color: var(--text); }
.sentiment-bar-bg { height: 7px; background: var(--border); border-radius: 99px; overflow: hidden; }
.sentiment-bar-fill { height: 100%; border-radius: 99px; transition: width .8s cubic-bezier(.4,0,.2,1); }
.sentiment-tag {
  display: inline-block; font-size: .7rem; font-weight: 600;
  padding: 2px 9px; border-radius: 99px; letter-spacing: .3px;
}
.tag-green  { background: #dcfce7; color: #15803d; }
.tag-yellow { background: #fef9c3; color: #a16207; }
.tag-red    { background: #fee2e2; color: #b91c1c; }
.review-counts {
  display: flex; align-items: center; gap: .3rem;
  margin-top: .45rem; font-size: .7rem; flex-wrap: wrap;
}
.count-pos   { color: #15803d; font-weight: 600; }
.count-neg   { color: #b91c1c; font-weight: 600; }
.count-sep   { color: var(--muted); }
.count-total { color: var(--muted); margin-left: .1rem; }

/* ── Card hover lift ──────────────────────────────────────── */
.card { transition: transform .2s ease, box-shadow .2s ease; }
.card:hover { transform: translateY(-3px); box-shadow: var(--shadow-md); }

/* ── Category Spotlight ───────────────────────────────────── */
.cat-spotlight {
  padding: 0 !important; overflow: hidden;
  display: flex; flex-direction: column;   /* card itself is a flex column */
}
.spotlight-slide {
  display: none;
  flex: 1;                                 /* slide fills all card height */
  flex-direction: column;
  justify-content: center;                 /* content vertically centred */
  padding: 1.4rem 1.3rem 1rem;
  animation: spotFadeIn .45s ease both;
}
.spotlight-slide.active { display: flex; } /* flex, not block */
@keyframes spotFadeIn { from { opacity:0; transform:scale(.97); } to { opacity:1; transform:scale(1); } }
.spotlight-emoji     { font-size: 2.8rem; line-height:1; margin-bottom:.45rem; }
.spotlight-cat-name  { font-size: 1.15rem; font-weight:800; color:var(--text); margin-bottom:.22rem; }
.spotlight-desc      { font-size:.75rem; color:var(--muted); line-height:1.55; margin-bottom:.8rem; }
.spotlight-explore-btn {
  display:inline-flex; align-items:center; gap:.35rem;
  padding:.44rem 1rem; background:var(--primary); color:#fff;
  border:none; border-radius:var(--radius-sm);
  font-size:.78rem; font-weight:700; font-family:inherit; cursor:pointer;
  transition:background .15s, transform .1s; align-self:flex-start;
}
.spotlight-explore-btn:hover { background:var(--primary-d); transform:scale(1.03); }
/* Footer — minimal strip at the very bottom */
.spotlight-footer {
  flex-shrink: 0;
  display:flex; align-items:center; justify-content:space-between;
  padding:.28rem .9rem .3rem; border-top:1px solid var(--border);
}
.spotlight-dots { display:flex; gap:.28rem; }
.spotlight-dot {
  width:6px; height:6px; border-radius:50%; background:var(--border);
  cursor:pointer; transition:background .2s, transform .2s;
}
.spotlight-dot.active { background:var(--primary); transform:scale(1.3); }
.spotlight-countdown { font-size:.62rem; color:var(--muted); font-weight:500; }
.spotlight-countdown strong { color:var(--primary); }

/* ── Center login (replaces hero banner) ──────────────────── */
.center-login-card { border-radius:var(--radius); border:1px solid var(--border); overflow:hidden; box-shadow:var(--shadow-md); }
.clg-gradient { padding:.95rem 1.3rem .8rem; display:flex; align-items:center; gap:1rem; }
.clg-left { flex:1; }
.clg-title1 { font-size:1.2rem; font-weight:800; color:var(--text); line-height:1.2; }
.clg-title2 { font-size:1.2rem; font-weight:800; line-height:1.2; margin-bottom:.22rem;
  background:linear-gradient(135deg, var(--primary), #dc2626);
  -webkit-background-clip:text; -webkit-text-fill-color:transparent; }
.clg-sub { font-size:.71rem; color:#92400e; line-height:1.5; }
.clg-emoji { font-size:2.6rem; line-height:1; flex-shrink:0; }
.clg-form { padding:.8rem 1.3rem .95rem; background:var(--surface); }

/* ── Smart Login UI ───────────────────── */
.smart-box {
  background: linear-gradient(135deg, #f3e7ff, #e6f7f1);
  padding: 1rem 1.2rem;
  border-radius: var(--radius);
}

.smart-left h2 {
  font-size: 1.2rem;
  font-weight: 800;
  margin-bottom: 4px;
}

.smart-left p {
  font-size: 0.75rem;
  color: var(--muted);
  margin-bottom: 10px;
}

.smart-form input {
  width: 100%;
  padding: 0.65rem;
  border-radius: var(--radius-sm);
  border: 1px solid var(--border);
  margin-bottom: 10px;
  font-size: 0.8rem;
}

.smart-form button {
  width: 100%;
  padding: 0.65rem;
  border-radius: var(--radius-sm);
  border: none;
  background: var(--primary); 
  color: white;
  font-weight: 700;
  cursor: pointer;
  transition: 0.2s;
}

.smart-form button:hover {
  background: var(--primary-d);
}

.privacy-text {
  font-size: 0.7rem;
  color: var(--muted);
  margin-top: 6px;
}

/* ── Popular strip category fade ─────────────────────────── */
@keyframes popFade { from { opacity:0; } to { opacity:1; } }

/* ── Home button (results page) ───────────────────────────── */
.home-btn {
  display: inline-flex; align-items: center; gap: .45rem;
  padding: .45rem 1rem; border-radius: 99px;
  background: var(--surface); border: 1.5px solid var(--primary);
  color: var(--primary); font-size: .8rem; font-weight: 700;
  text-decoration: none; font-family: inherit;
  transition: background .2s, color .2s, box-shadow .2s;
  box-shadow: var(--shadow-sm); white-space: nowrap; flex-shrink: 0;
}
.home-btn:hover { background: var(--primary); color: #fff; box-shadow: 0 4px 14px rgba(249,115,22,.35); }
.home-btn svg { width:15px; height:15px; flex-shrink:0; }

/* ── Results page layout ──────────────────────────────────── */
.results-page-main { max-width:1200px; margin:0 auto; padding:1rem 1.2rem 1.5rem; height:100vh; overflow-y:auto; }
.res-topbar {
  display: flex; align-items: center; gap: 1rem;
  margin-bottom: 1.4rem; padding-bottom: 1rem;
  border-bottom: 1px solid var(--border);
}
.res-hdr { flex: 1; text-align: center; }
.res-title { font-size: 1.5rem; font-weight: 800; color: var(--text); margin: .25rem 0 .18rem; }
.res-topbar-spacer { width: 100px; flex-shrink: 0; }

/* ── Full-viewport layout ─────────────────────────────────── */

.main {
  /* make main a flex column so page-grid + popular-strip share the space */
  display: flex;
  flex-direction: column;
  padding: .45rem 1rem 0;
}
.page-grid {
  flex: 1;             /* grid fills all remaining vertical space */
  min-height: 0;       /* allow flex child to shrink below content size */
  gap: .45rem;
  align-items: stretch; /* all 3 column divs stretch to same height */
}
/* Columns must have min-height:0 so flex stretching works */
.left-col   { gap:.38rem; min-height:0; }
.center-col { gap:.38rem; min-height:0; }
.right-col  { gap:.32rem; min-height:0; }

/* Expandable card in each column fills the leftover column height */
.left-col   > .cat-spotlight { flex:1; min-height:0; overflow:hidden; }
.center-col > .why-card      { flex:1; min-height:0; overflow:hidden; }
.right-col  > .stat-card     { flex:1; min-height:0; }

/* Tighten fixed-height cards so they leave room for the expandable one */
.hero-card  { padding:.68rem .95rem .62rem; flex-shrink:0; }
.how-card   { padding:.58rem 1rem; flex-shrink:0; }
.why-card   { padding:.58rem 1rem; } /* will stretch via flex:1 above */
.center-login-card { flex-shrink:0; }
.stat-card  { padding:.5rem .7rem; }
.stat-num   { font-size:1.05rem; }
.stat-sub   { font-size:.58rem; margin-bottom:.3rem; }
.sparkline-wrap { height:20px; }

/* Popular strip sits flush below the grid, never grows */
.popular-strip  { flex-shrink:0; margin-top:0; padding:.55rem 1rem; }
.popular-items  { display:flex; gap:.55rem; animation:popFade .4s ease both; }

/* Theme overrides applied via JS style.setProperty on :root */
  </style>
</head>
<body class="{{ 'home-page' if not show_results else '' }}">

<!-- HEADER -->
<header class="header">
  <div class="header-inner">
    <a href="/" class="logo-wrap">
      <div class="logo-box"><em>e</em></div>
      <span class="logo-text">Buss</span>
    </a>
    <span class="header-tagline">E-Commerce Recommendation System</span>

    <div class="header-center">
      <div class="theme-picker-wrap">
        <button class="theme-icon-btn" id="themeToggle" title="Change theme" aria-label="Change theme">
          <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" width="14" height="14">
            <circle cx="12" cy="12" r="3"/>
            <path d="M12 1v2M12 21v2M4.22 4.22l1.42 1.42M18.36 18.36l1.42 1.42M1 12h2M21 12h2M4.22 19.78l1.42-1.42M18.36 5.64l1.42-1.42"/>
          </svg>
          Theme
        </button>
        <div class="theme-dropdown" id="themeDropdown">
          <p class="theme-dropdown-label">Choose Theme</p>
          <div class="theme-swatches">
            <button class="theme-btn active" data-theme="default" title="Orange">
              <span class="theme-dot" style="background:#f97316"></span>
              <span class="theme-name">Orange</span>
            </button>
            <button class="theme-btn" data-theme="rose" title="Rose">
              <span class="theme-dot" style="background:#e11d48"></span>
              <span class="theme-name">Rose</span>
            </button>
            <button class="theme-btn" data-theme="teal" title="Teal">
              <span class="theme-dot" style="background:#0d9488"></span>
              <span class="theme-name">Teal</span>
            </button>
            <button class="theme-btn" data-theme="amber" title="Amber">
              <span class="theme-dot" style="background:#d97706"></span>
              <span class="theme-name">Amber</span>
            </button>
            <button class="theme-btn" data-theme="dark" title="Dark">
              <span class="theme-dot" style="background:#1e293b"></span>
              <span class="theme-name">Dark</span>
            </button>
          </div>
        </div>
      </div>
    </div>

    <div class="header-right">
      <div class="header-name-wrap">
        <span class="name-label">Deepa Aggarwal</span>
        <span class="batch-label">AIML · C74 Batch</span>
      </div>
      <svg class="info-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
        <circle cx="12" cy="12" r="10"/>
        <line x1="12" y1="8" x2="12" y2="12"/>
        <line x1="12" y1="16" x2="12.01" y2="16"/>
      </svg>
    </div>
  </div>
</header>

{% if show_results %}
<!-- ═══════════════ RESULTS PAGE ═══════════════ -->
<main class="results-page-main">
  <div class="res-topbar">
    <a href="/" class="home-btn">
      <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
        <path d="M3 9.5L12 3l9 6.5V20a1 1 0 0 1-1 1H4a1 1 0 0 1-1-1z"/>
        <polyline points="9 21 9 12 15 12 15 21"/>
      </svg>
      Home
    </a>
    <div class="res-hdr">
      <span class="results-engine-badge badge-user">{{ engine_label.replace(' CF', '') }}</span>
      <h2 class="res-title">Top 5 Recommendations for <span class="user-badge">{{ username }}</span></h2>
      <p class="results-sub">Filtered from 20 {{ engine_label }} candidates · Ranked by Wilson confidence score</p>
    </div>
    <div class="res-topbar-spacer"></div>
  </div>
  <div class="cards-grid">
    {% for item in recommendations %}
    <div class="product-card" style="animation-delay:{{ loop.index0 * 0.08 }}s">
      <div class="rank-badge">
        {% if loop.index == 1 %}🥇
        {% elif loop.index == 2 %}🥈
        {% elif loop.index == 3 %}🥉
        {% else %}#{{ loop.index }}
        {% endif %}
      </div>
      <div class="product-info">
        <p class="product-name" title="{{ item.product }}">{{ item.product }}</p>
        <div class="sentiment-bar-wrap">
          <div class="sentiment-bar-label">
            <span>Confidence Score</span>
            <strong>{{ item.wilson_score }}%</strong>
          </div>
          <div class="sentiment-bar-bg">
            <div class="sentiment-bar-fill"
              style="width:{{ item.wilson_score }}%;
                     background:{% if item.wilson_score >= 70 %}#22c55e{% elif item.wilson_score >= 40 %}#f59e0b{% else %}#ef4444{% endif %}">
            </div>
          </div>
        </div>
        <span class="sentiment-tag
          {% if item.wilson_score >= 70 %}tag-green
          {% elif item.wilson_score >= 40 %}tag-yellow
          {% else %}tag-red{% endif %}">
          {% if item.wilson_score >= 70 %}✔ Highly Recommended
          {% elif item.wilson_score >= 40 %}~ Mixed Reviews
          {% else %}✖ Low Rating{% endif %}
        </span>
        {% if item.total_reviews > 0 %}
        <div class="review-counts">
          <span class="count-pos">✓ {{ item.positive_reviews }} pos</span>
          <span class="count-sep">·</span>
          <span class="count-neg">✗ {{ item.negative_reviews }} neg</span>
          <span class="count-sep">·</span>
          <span class="count-total">{{ item.positive_sentiment_pct }}% raw · {{ item.total_reviews }} reviews</span>
        </div>
        {% endif %}
      </div>
    </div>
    {% endfor %}
  </div>
</main>
<footer class="footer">
  © 2025 eBuss &nbsp;·&nbsp; Built by <strong>Deepa Aggarwal</strong> (AIML C74 Batch)
  &nbsp;·&nbsp; E-Commerce Product Recommendation System
  &nbsp;·&nbsp; Flask · scikit-learn · NLTK
</footer>

{% else %}
<!-- ═══════════════ HOME PAGE ═══════════════ -->
<!-- MAIN -->
<main class="main">
  <div class="page-grid">

    <!-- LEFT COLUMN -->
    <div class="left-col">

      <!-- Hero card -->
      <div class="card hero-card">
        <div class="hero-bag">🛍️</div>
        <p class="hero-greeting">Hi there! 👋</p>
        <p class="hero-title1">Your Personal</p>
        <p class="hero-title2">Shopping Assistant</p>
        <p class="hero-sub">Get personalized product recommendations based on real customer experiences</p>
        <div class="hero-checks">
          <div class="hero-check">
            <span class="check-icon">✓</span>
            <span>Trusted by thousands of happy shoppers</span>
          </div>
          <div class="hero-check">
            <span class="check-icon">✓</span>
            <span>Recommendations tailored just for you</span>
          </div>
          <div class="hero-check">
            <span class="check-icon">✓</span>
            <span>Discover products you'll love</span>
          </div>
        </div>
      </div>

      <!-- Category Spotlight Carousel -->
      <div class="card cat-spotlight" id="catSpotlight">
        <div class="spotlight-slide active" style="background:linear-gradient(135deg,#ede9fe,#ddd6fe)">
          <div class="spotlight-emoji">👗</div>
          <div class="spotlight-cat-name">Fashion</div>
          <div class="spotlight-desc">Trendy outfits, accessories &amp; seasonal styles for every occasion</div>
          <button class="spotlight-explore-btn">Explore →</button>
        </div>
        <div class="spotlight-slide" style="background:linear-gradient(135deg,#fff7ed,#fed7aa)">
          <div class="spotlight-emoji">🏠</div>
          <div class="spotlight-cat-name">Home &amp; Kitchen</div>
          <div class="spotlight-desc">Essentials &amp; décor to make your living space beautiful</div>
          <button class="spotlight-explore-btn">Explore →</button>
        </div>
        <div class="spotlight-slide" style="background:linear-gradient(135deg,#eff6ff,#bfdbfe)">
          <div class="spotlight-emoji">📱</div>
          <div class="spotlight-cat-name">Electronics</div>
          <div class="spotlight-desc">Latest gadgets, smart devices &amp; cutting-edge tech</div>
          <button class="spotlight-explore-btn">Explore →</button>
        </div>
        <div class="spotlight-slide" style="background:linear-gradient(135deg,#fdf2f8,#fce7f3)">
          <div class="spotlight-emoji">💄</div>
          <div class="spotlight-cat-name">Beauty &amp; Health</div>
          <div class="spotlight-desc">Skincare, cosmetics &amp; wellness products you'll love</div>
          <button class="spotlight-explore-btn">Explore →</button>
        </div>
        <div class="spotlight-slide" style="background:linear-gradient(135deg,#f0fdf4,#bbf7d0)">
          <div class="spotlight-emoji">⚽</div>
          <div class="spotlight-cat-name">Sports &amp; Outdoors</div>
          <div class="spotlight-desc">Gear up for your active lifestyle &amp; outdoor adventures</div>
          <button class="spotlight-explore-btn">Explore →</button>
        </div>
        <div class="spotlight-footer">
          <div class="spotlight-dots">
            <span class="spotlight-dot active"></span>
            <span class="spotlight-dot"></span>
            <span class="spotlight-dot"></span>
            <span class="spotlight-dot"></span>
            <span class="spotlight-dot"></span>
          </div>
          <div class="spotlight-countdown">Next in <strong id="spotCountdown">0:30</strong></div>
        </div>
      </div>

    </div><!-- /left-col -->

    <!-- CENTER COLUMN -->
    <div class="center-col">

      <!-- Center login (gradient hero + form) -->
      <div class="center-login-card">
        <div class="smart-box">
          <div class="smart-left">
            <h2>Smart Picks, Just for You ✨</h2>
            <p>Get personalized product recommendations in seconds.</p>
          </div>

          <div class="smart-form">
            <form action="/recommend" method="POST" id="recForm">
              
              <input 
                type="text" 
                name="username" 
                list="users-list"
                placeholder="Enter username (e.g. 01impala, james)" 
                required
              >
              <datalist id="users-list"></datalist>

              <button type="submit">
              <span class="btn-text">✨ Get My Recommendations</span>
              <svg id="spinner" class="spin hidden" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" width="14" height="14"><circle cx="12" cy="12" r="10" stroke-opacity=".25"/><path d="M12 2a10 10 0 0 1 10 10" stroke-linecap="round"/></svg>
            </button>

            </form>

            <p class="privacy-text">
              🛡️ We respect your privacy. Your data is safe with us.
            </p>
          </div>
          {% if error %}
            <div class="alert alert-error" style="margin-top:.6rem">
              <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" width="14" height="14"><circle cx="12" cy="12" r="10"/><line x1="12" y1="8" x2="12" y2="12"/><line x1="12" y1="16" x2="12.01" y2="16"/></svg>
              {{ error }}
            </div>
          {% endif %}
        </div>
      </div>

      <!-- How it works -->
      <div class="card how-card">
        <p class="section-heading">🔧 How it works?</p>
        <div class="steps-row">
          <div class="step-item">
            <div class="step-circle">1</div>
            <p class="step-text">You enter username</p>
          </div>
          <span class="step-arrow">→</span>
          <div class="step-item">
            <div class="step-circle">2</div>
            <p class="step-text">We analyze reviews</p>
          </div>
          <span class="step-arrow">→</span>
          <div class="step-item">
            <div class="step-circle">3</div>
            <p class="step-text">AI finds top products</p>
          </div>
          <span class="step-arrow">→</span>
          <div class="step-item">
            <div class="step-circle">4</div>
            <p class="step-text">Get recommendations you'll love</p>
          </div>
        </div>
      </div>

      <!-- Why better -->
      <div class="card why-card">
        <p class="section-heading">Why our recommendations are better?</p>
        <div class="why-features">
          <div class="why-item">
            <div class="why-icon-circle" style="background:#dcfce7">👥</div>
            <p class="why-text">Based on real users with similar taste</p>
          </div>
          <div class="why-item">
            <div class="why-icon-circle" style="background:#fce7f3">❤️</div>
            <p class="why-text">Products you're likely to love</p>
          </div>
          <div class="why-item">
            <div class="why-icon-circle" style="background:#dbeafe">📈</div>
            <p class="why-text">Ranked by popularity &amp; rating</p>
          </div>
          <div class="why-item">
            <div class="why-icon-circle" style="background:#fff7ed">🛡️</div>
            <p class="why-text">Quality picks you can trust</p>
          </div>
        </div>
      </div>

    </div><!-- /center-col -->

    <!-- RIGHT COLUMN -->
    <div class="right-col">

      <div class="stat-card">
        <div class="stat-top">
          <div class="stat-icon-circle" style="background:#ede9fe; color:#7c3aed;">💬</div>
          <div class="stat-num">27K+</div>
        </div>
        <p class="stat-label">Reviews Analyzed</p>
        <p class="stat-sub">Real customer feedback</p>
        <div class="sparkline-wrap"><canvas id="spark1" height="26"></canvas></div>
      </div>

      <div class="stat-card">
        <div class="stat-top">
          <div class="stat-icon-circle" style="background:#dcfce7; color:#15803d;">🛍️</div>
          <div class="stat-num">271</div>
        </div>
        <p class="stat-label">Products</p>
        <p class="stat-sub">Across categories</p>
        <div class="sparkline-wrap"><canvas id="spark2" height="26"></canvas></div>
      </div>

      <div class="stat-card">
        <div class="stat-top">
          <div class="stat-icon-circle" style="background:#fff7ed; color:#ea580c;">⭐</div>
          <div class="stat-num">92.3%</div>
        </div>
        <p class="stat-label">Recommendation Score</p>
        <p class="stat-sub">High relevance matches</p>
        <div class="sparkline-wrap"><canvas id="spark3" height="26"></canvas></div>
      </div>

      <div class="stat-card">
        <div class="stat-top">
          <div class="stat-icon-circle" style="background:#fee2e2; color:#b91c1c;">🏆</div>
          <div class="stat-num">Top 5</div>
        </div>
        <p class="stat-label">Best Picks</p>
        <p class="stat-sub">For you, every time</p>
        <div class="sparkline-wrap"><canvas id="spark4" height="26"></canvas></div>
      </div>

    </div><!-- /right-col -->

  </div><!-- /page-grid -->

  <!-- Popular Right Now strip — synced with category spotlight -->
  <div class="popular-strip">
    <div class="popular-header">
      <span class="popular-title">Popular Right Now 🔥 &nbsp;<span id="popCatLabel" style="font-size:.75rem;font-weight:600;color:var(--primary)">in Fashion</span></span>
      <a href="javascript:void(0)" class="popular-link">View All →</a>
    </div>
    <div class="popular-items" id="popularItems">
      <div class="popular-item"><span class="popular-icon">👗</span><span class="popular-name">Floral Dresses</span><span class="pop-badge pop-orange">Trending</span></div>
      <div class="popular-item"><span class="popular-icon">👟</span><span class="popular-name">Sneakers</span><span class="pop-badge pop-yellow">Bestseller</span></div>
      <div class="popular-item"><span class="popular-icon">👜</span><span class="popular-name">Handbags</span><span class="pop-badge pop-blue">Top Rated</span></div>
      <div class="popular-item"><span class="popular-icon">🧣</span><span class="popular-name">Scarves &amp; Stoles</span><span class="pop-badge pop-green">Most Loved</span></div>
      <div class="popular-item"><span class="popular-icon">👒</span><span class="popular-name">Sun Hats</span><span class="pop-badge pop-purple">⭐ Popular</span></div>
    </div>
  </div>

</main>

<!-- FOOTER -->
<footer class="footer">
  © 2025 eBuss &nbsp;·&nbsp; Built by <strong>Deepa Aggarwal</strong> (AIML C74 Batch)
  &nbsp;·&nbsp; E-Commerce Product Recommendation System
</footer>
{% endif %}

<script>
// ── Sparklines ────────────────────────────────────────────
window.addEventListener('load', function () {
  if (typeof Chart === 'undefined') return;
  (function () {
    function sparkline(id, data, color) {
      var ctx = document.getElementById(id);
      if (!ctx) return;
      new Chart(ctx, {
        type: 'line',
        data: {
          labels: data.map(function(_, i) { return i; }),
          datasets: [{ data: data, borderColor: color, borderWidth: 2,
            fill: true, backgroundColor: color + '22',
            pointRadius: 0, tension: 0.4 }]
        },
        options: {
          scales: { x: { display: false }, y: { display: false } },
          plugins: { legend: { display: false }, tooltip: { enabled: false } },
          animation: { duration: 1000 }
        }
      });
    }
    sparkline('spark1', [18,22,25,21,27,24,28], '#7c3aed');
    sparkline('spark2', [260,265,268,270,271,271], '#22c55e');
    sparkline('spark3', [88,90,91,92,92,92], '#f97316');
    sparkline('spark4', [3,4,4,5,5,5], '#ef4444');
  }());
}); // end window.load

// Fetch all valid usernames for autocomplete (home page only)
if (document.getElementById('users-list')) {
  fetch('/users')
    .then(r => r.json())
    .then(data => {
      const dl = document.getElementById('users-list');
      if (!dl) return;
      data.users.forEach(u => {
        const opt = document.createElement('option');
        opt.value = u;
        dl.appendChild(opt);
      });
    })
    .catch(() => {});
}

// Show spinner on form submit
const form = document.getElementById('recForm');
if (form) {
  form.addEventListener('submit', () => {
    const btnText = form.querySelector('.btn-text');
    const spinner = form.querySelector('#spinner');
    if (btnText) btnText.classList.add('hidden');
    if (spinner) spinner.classList.remove('hidden');
  });
}

// Animate sentiment bars from 0 on results page
(function () {
  const bars = document.querySelectorAll('.sentiment-bar-fill');
  bars.forEach(function (bar) {
    const target = bar.style.width;
    bar.style.width = '0%';
    setTimeout(function () { bar.style.width = target; }, 200);
  });
}());

// Category Spotlight + Popular strip (synced)
(function () {
  var DURATION = 30;

  // Products per category index (matches spotlight slide order)
  var CAT_DATA = [
    { label: 'in Fashion', products: [
      { i:'👗', n:'Floral Dresses',     b:'Trending',   c:'pop-orange' },
      { i:'👟', n:'Sneakers',           b:'Bestseller', c:'pop-yellow' },
      { i:'👜', n:'Handbags',           b:'Top Rated',  c:'pop-blue'   },
      { i:'🧣', n:'Scarves & Stoles',   b:'Most Loved', c:'pop-green'  },
      { i:'👒', n:'Sun Hats',           b:'Popular',    c:'pop-purple' }
    ]},
    { label: 'in Home & Kitchen', products: [
      { i:'🍳', n:'Non-Stick Cookware', b:'Trending',   c:'pop-orange' },
      { i:'☕', n:'Coffee Makers',      b:'Bestseller', c:'pop-yellow' },
      { i:'🪴', n:'Indoor Plants',      b:'Top Rated',  c:'pop-blue'   },
      { i:'🛋️', n:'Cushion Covers',    b:'Most Loved', c:'pop-green'  },
      { i:'🕯️', n:'Aroma Candles',     b:'Popular',    c:'pop-purple' }
    ]},
    { label: 'in Electronics', products: [
      { i:'⌚', n:'Smart Watches',        b:'Trending',   c:'pop-orange' },
      { i:'🎧', n:'Wireless Earbuds',     b:'Bestseller', c:'pop-yellow' },
      { i:'📱', n:'Phone Cases',          b:'Top Rated',  c:'pop-blue'   },
      { i:'💻', n:'Laptop Stands',        b:'Most Loved', c:'pop-green'  },
      { i:'🖱️', n:'Gaming Mice',         b:'Popular',    c:'pop-purple' }
    ]},
    { label: 'in Beauty & Health', products: [
      { i:'💄', n:'Lipstick Sets',        b:'Trending',   c:'pop-orange' },
      { i:'🧴', n:'Moisturizers',         b:'Bestseller', c:'pop-yellow' },
      { i:'🌸', n:'Perfume Sets',         b:'Top Rated',  c:'pop-blue'   },
      { i:'💅', n:'Nail Art Kits',        b:'Most Loved', c:'pop-green'  },
      { i:'🧖', n:'Face Masks',           b:'Popular',    c:'pop-purple' }
    ]},
    { label: 'in Sports & Outdoors', products: [
      { i:'🧘', n:'Yoga Mats',            b:'Trending',   c:'pop-orange' },
      { i:'💪', n:'Resistance Bands',     b:'Bestseller', c:'pop-yellow' },
      { i:'⚽', n:'Sports Bottles',       b:'Top Rated',  c:'pop-blue'   },
      { i:'🏊', n:'Swimming Goggles',     b:'Most Loved', c:'pop-green'  },
      { i:'🎒', n:'Gym Bags',             b:'Popular',    c:'pop-purple' }
    ]}
  ];

  var slides    = document.querySelectorAll('#catSpotlight .spotlight-slide');
  var dots      = document.querySelectorAll('#catSpotlight .spotlight-dot');
  var cdEl      = document.getElementById('spotCountdown');
  var popItems  = document.getElementById('popularItems');
  var popLabel  = document.getElementById('popCatLabel');
  if (!slides.length) return;

  var current = 0;
  var remaining = DURATION;
  var ticker;

  function updatePopular(idx) {
    var cat = CAT_DATA[idx];
    if (!cat || !popItems) return;
    if (popLabel) popLabel.textContent = cat.label;
    popItems.style.animation = 'none';
    popItems.offsetHeight; // reflow to restart animation
    popItems.style.animation = '';
    popItems.innerHTML = cat.products.map(function (p) {
      return '<div class="popular-item">' +
        '<span class="popular-icon">' + p.i + '</span>' +
        '<span class="popular-name">' + p.n + '</span>' +
        '<span class="pop-badge ' + p.c + '">' + p.b + '</span>' +
        '</div>';
    }).join('');
  }

  function goTo(idx) {
    slides[current].classList.remove('active');
    dots[current].classList.remove('active');
    current = (idx + slides.length) % slides.length;
    slides[current].classList.add('active');
    dots[current].classList.add('active');
    remaining = DURATION;
    updateCountdown();
    updatePopular(current);
  }

  function updateCountdown() {
    if (!cdEl) return;
    var m = Math.floor(remaining / 60);
    var s = remaining % 60;
    cdEl.textContent = m + ':' + (s < 10 ? '0' : '') + s;
  }

  dots.forEach(function (dot, i) {
    dot.addEventListener('click', function () {
      clearInterval(ticker);
      goTo(i);
      startTicker();
    });
  });

  function startTicker() {
    ticker = setInterval(function () {
      remaining--;
      updateCountdown();
      if (remaining <= 0) goTo(current + 1);
    }, 1000);
  }

  updateCountdown();
  startTicker();
}());

// Theme switcher
(function () {
  var THEMES = {
    rose:  { '--primary':'#e11d48','--primary-d':'#be123c','--primary-l':'#ffe4e6','--bg':'#f8fafc','--surface':'#ffffff','--border':'#e2e8f0','--text':'#1e293b','--muted':'#64748b' },
    teal:  { '--primary':'#0d9488','--primary-d':'#0f766e','--primary-l':'#ccfbf1','--bg':'#f8fafc','--surface':'#ffffff','--border':'#e2e8f0','--text':'#1e293b','--muted':'#64748b' },
    amber: { '--primary':'#d97706','--primary-d':'#b45309','--primary-l':'#fef3c7','--bg':'#f8fafc','--surface':'#ffffff','--border':'#e2e8f0','--text':'#1e293b','--muted':'#64748b' },
    dark:  { '--primary':'#818cf8','--primary-d':'#6366f1','--primary-l':'#312e81','--bg':'#0f172a','--surface':'#1e293b','--border':'#334155','--text':'#f1f5f9','--muted':'#94a3b8' }
  };
  var DEFAULTS = { '--primary':'#f97316','--primary-d':'#ea6f10','--primary-l':'#fff7ed','--bg':'#f8fafc','--surface':'#ffffff','--border':'#e2e8f0','--text':'#1e293b','--muted':'#64748b' };

  function applyTheme(theme) {
    var root = document.documentElement;
    var vars = THEMES[theme] || DEFAULTS;
    Object.keys(DEFAULTS).forEach(function(k) {
      root.style.setProperty(k, vars[k] || DEFAULTS[k]);
    });
  }

  var toggle   = document.getElementById('themeToggle');
  var dropdown = document.getElementById('themeDropdown');
  var btns     = document.querySelectorAll('.theme-btn');
  if (!toggle || !dropdown) return;

  var saved = localStorage.getItem('ebuss-theme') || 'default';
  applyTheme(saved);
  btns.forEach(function (b) {
    b.classList.toggle('active', b.dataset.theme === saved);
  });

  toggle.addEventListener('click', function (e) {
    e.stopPropagation();
    dropdown.classList.toggle('open');
  });
  document.addEventListener('click', function () { dropdown.classList.remove('open'); });
  dropdown.addEventListener('click', function (e) { e.stopPropagation(); });

  btns.forEach(function (btn) {
    btn.addEventListener('click', function () {
      btns.forEach(function (b) { b.classList.remove('active'); });
      btn.classList.add('active');
      applyTheme(btn.dataset.theme);
      localStorage.setItem('ebuss-theme', btn.dataset.theme);
      dropdown.classList.remove('open');
    });
  });
}());

</script>
</body>
</html>"""


# ---------------------------------------------------------------------------
# Routes
# ---------------------------------------------------------------------------

@app.route('/', methods=['GET'])
def index():
    return render_template_string(_HTML_TEMPLATE, recommendations=None, username=None,
                                  engine_label=ENGINE_LABEL, error=None, show_results=False)


@app.route('/recommend', methods=['POST'])
def recommend():
    username = request.form.get('username', '').strip()

    if not username:
        return render_template_string(
            _HTML_TEMPLATE,
            recommendations=None,
            username=None,
            engine_label=ENGINE_LABEL,
            error='Please enter a username.',
            show_results=False
        )

    success, result = get_recommendations(username)

    if not success:
        return render_template_string(
            _HTML_TEMPLATE,
            recommendations=None,
            username=username,
            engine_label=ENGINE_LABEL,
            error=result,
            show_results=False
        )

    return render_template_string(
        _HTML_TEMPLATE,
        recommendations=result,
        username=username,
        engine_label=ENGINE_LABEL,
        error=None,
        show_results=True
    )


@app.route('/users', methods=['GET'])
def users():
    """Return all valid usernames as JSON (used for frontend autocomplete)."""
    return jsonify({'users': get_all_users()})


@app.route('/health', methods=['GET'])
def health():
    return jsonify({'status': 'ok', 'app': 'Ebuss Recommendation System'})


if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)
