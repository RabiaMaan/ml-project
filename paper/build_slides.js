// In-class presentation for the CS 871 final paper: 9 slides for an 8-minute team slot (Maryam: problem and data;
// Rabia: pipeline and results against baselines; Saida: evaluation, limitation and next step).
// Numbers are the ones printed in paper/main.tex. Figures come from paper/figs (run paper/make_figures.py first).
//
//   npm install pptxgenjs          (once, anywhere on NODE_PATH)
//   node paper/build_slides.js     ->  docs/CS871_Presentation.pptx
//
// PPTX_SKILL_DIR may point at a folder holding scripts/apply_theme.js; without it the deck keeps Office's stock theme colours.
const path = require("path");
const fs = require("fs");
const pptxgen = require("pptxgenjs");

const OUT = process.argv[2] || path.join("docs", "CS871_Presentation.pptx");
const FIG = (f) => path.join("paper", "figs", f);

const THEME = {
  name: "Smoke or Stagnation",
  headFontFace: "Arial",
  bodyFontFace: "Calibri",
  colors: {
    dk1: "2B2B2B", lt1: "FFFFFF", dk2: "5B6770", lt2: "EAF4F9",
    accent1: "E8590C",   // ember: fires
    accent2: "3A8FB7",   // template blue: weather and stagnation
    accent3: "2F9E44",   // pass
    accent4: "C92A2A",   // fail
    accent5: "6EC1E4", accent6: "8FA3AD", hlink: "3A8FB7", folHlink: "5B6770",
  },
};
const H = THEME.colors;
const PANEL = "D3E7F1";                                        // the template's large blue panel

const pres = new pptxgen();
pres.layout = "LAYOUT_WIDE";                                   // 13.33 x 7.5 in
pres.theme = { headFontFace: THEME.headFontFace, bodyFontFace: THEME.bodyFontFace };
pres.title = "Smoke or Stagnation? CS 871 final presentation";
const C = pres.SchemeColor;

pres.defineSlideMaster({
  title: "Cover",
  background: { color: H.lt1 },
  objects: [
    { rect: { x: 2.2, y: 0, w: 11.133, h: 5.5, fill: { color: PANEL } } },
    { rect: { x: 0, y: 5.5, w: 13.333, h: 2.0, fill: { color: H.lt2 } } },
    { image: { x: 10.55, y: 0.5, w: 1.0, h: 1.0, path: FIG("logo_nust.png") } },
    { image: { x: 11.75, y: 0.5, w: 1.0, h: 1.0, path: FIG("logo_seecs.png") } },
    { line: { x: 1.1, y: 2.3, w: 0, h: 2.2, line: { color: "D9DEE2", width: 1.5 } } },
    { placeholder: { options: { name: "title", type: "title", x: 2.75, y: 1.55, w: 10.0, h: 1.7, fontSize: 46, bold: true, color: C.text1, align: "left", valign: "bottom", margin: 0 }, text: "" } },
    { placeholder: { options: { name: "body", type: "body", x: 2.75, y: 3.4, w: 9.6, h: 0.9, fontSize: 20, color: C.text2, align: "left", valign: "top", margin: 0 }, text: "" } },
  ],
  slideNumber: { x: 0.75, y: 0.95, w: 0.8, h: 0.4, fontSize: 18, bold: true, color: H.accent5, align: "left" },
});
pres.defineSlideMaster({
  title: "Content",
  background: { color: H.lt1 },
  objects: [
    { placeholder: { options: { name: "title", type: "title", x: 0.6, y: 0.62, w: 12.1, h: 0.88, fontSize: 32, bold: true, color: C.text1, align: "left", valign: "middle", margin: 0 }, text: "" } },
  ],
  slideNumber: { x: 0.6, y: 0.28, w: 0.8, h: 0.3, fontSize: 14, bold: true, color: H.accent5, align: "left" },
});

// ---------------------------------------------------------------- helpers
const warnings = [];
let cur = 0;
function text(slide, str, o) {
  // rough fit check: average glyph about 0.5 em wide, lines 1.2 em tall
  const plain = Array.isArray(str) ? str.map((r) => r.text).join(" ") : str;
  if (o.w && o.h && o.fontSize) {
    const perLine = Math.max(1, Math.floor((o.w * 72) / (o.fontSize * 0.5)));
    const paras = Array.isArray(str) ? str.map((r) => r.text) : [str];
    const lines = paras.reduce((n, p) => n + Math.max(1, Math.ceil(p.length / perLine)), 0);
    if (lines * o.fontSize * 1.22 > o.h * 72 + 2) warnings.push(`slide ${cur}: "${plain.slice(0, 40)}" needs ${lines} lines in ${o.h} in`);
  }
  const { fit1, ...rest } = o;
  slide.addText(str, Object.assign({ isTextBox: true, margin: 0, color: C.text1, valign: "top" }, rest));
}
function card(slide, x, y, w, h, name, fill) {
  slide.addShape(pres.ShapeType.roundRect, { x, y, w, h, rectRadius: 0.08, fill: { color: fill || C.background2 }, line: { type: "none" }, objectName: name });
}
function stat(slide, x, y, w, big, label, color, name) {
  card(slide, x, y, w, 1.75, name);
  text(slide, big, { x: x + 0.25, y: y + 0.15, w: w - 0.5, h: 0.8, fontSize: 40, bold: true, color, fontFace: THEME.headFontFace, valign: "middle" });
  text(slide, label, { x: x + 0.25, y: y + 0.98, w: w - 0.5, h: 0.65, fontSize: 14, color: C.text2 });
}
function dot(slide, x, y, label, color) {
  slide.addShape(pres.ShapeType.ellipse, { x, y, w: 0.55, h: 0.55, fill: { color }, line: { type: "none" } });
  slide.addText(label, { x, y, w: 0.55, h: 0.55, fontSize: 18, bold: true, color: C.background1, align: "center", valign: "middle", margin: 0, isTextBox: true });
}
function slide_arrow(slide, x, y) {
  slide.addShape(pres.ShapeType.rightArrow, { x, y, w: 0.2, h: 0.2, fill: { color: C.accent5 }, line: { type: "none" } });
}
function content(section, presenter, title) {
  cur += 1;
  const s = pres.addSlide({ masterName: "Content", sectionTitle: section });
  s.addText(title, { placeholder: "title" });
  text(s, presenter, { x: 8.7, y: 0.28, w: 4.0, h: 0.3, fontSize: 13, color: C.text2, align: "right" });
  return s;
}
function bullets(slide, items, o) {
  const runs = items.map((t, i) => ({ text: t, options: { bullet: true, breakLine: i < items.length - 1, paraSpaceAfter: 8 } }));
  text(slide, runs, o);
}
// rows: arrays of strings or { t, bold, color, align, fill }; the first row is the header
function grid(slide, x, y, colW, rowH, rows, name) {
  const W = colW.reduce((a, b) => a + b, 0);
  let yy = y;
  rows.forEach((row, r) => {
    const h = Array.isArray(rowH) ? rowH[r] : rowH;
    const tint = r === 0 ? C.accent2 : row.some((c) => c && c.fill) ? C.background2 : null;
    if (tint) slide.addShape(pres.ShapeType.rect, { x, y: yy, w: W, h, fill: { color: tint }, line: { type: "none" }, objectName: `${name} row ${r} fill` });
    else slide.addShape(pres.ShapeType.line, { x, y: yy + h, w: W, h: 0, line: { color: "D9E6EE", width: 0.75 }, objectName: `${name} row ${r} rule` });
    let xx = x;
    row.forEach((cell, c) => {
      const o = typeof cell === "string" ? { t: cell } : cell;
      text(slide, o.t, { x: xx + 0.12, y: yy, w: colW[c] - 0.24, h, fontSize: r === 0 ? 14 : 15, bold: r === 0 || !!o.bold,
        color: r === 0 ? C.background1 : o.color || C.text1, align: o.align || (c === 0 ? "left" : "center"), valign: "middle", fit1: true });
      xx += colW[c];
    });
    yy += h;
  });
}
const CHART = {
  catAxisLabelColor: H.dk2, valAxisLabelColor: H.dk2, catAxisLabelFontFace: "+mn-lt", valAxisLabelFontFace: "+mn-lt",
  catAxisLabelFontSize: 13, valAxisLabelFontSize: 12, dataLabelFontFace: "+mn-lt", dataLabelFontSize: 12, dataLabelColor: H.dk1,
  legendFontFace: "+mn-lt", legendFontSize: 13, legendColor: H.dk2, titleFontFace: "+mn-lt", titleFontSize: 14, titleColor: H.dk2,
  valGridLine: { color: "D9E6EE", size: 0.75 }, catGridLine: { style: "none" }, showValue: true,
};

// ================================================================ Maryam: problem, data, method
const M = "Maryam Fatima", SEC1 = "Problem and data (Maryam)";
pres.addSection({ title: SEC1 });

cur += 1;
let s = pres.addSlide({ masterName: "Cover", sectionTitle: SEC1 });
s.addText("Smoke or Stagnation?", { placeholder: "title" });
s.addText("How much of Punjab's smog-season PM2.5 comes from crop-residue fires?", { placeholder: "body" });
s.addShape(pres.ShapeType.roundRect, { x: 2.75, y: 0.75, w: 4.9, h: 0.5, rectRadius: 0.25, fill: { color: "BCDCEB" }, line: { type: "none" }, objectName: "Course pill" });
text(s, "CS 871 Machine Learning  ·  Fall 2026", { x: 2.75, y: 0.75, w: 4.9, h: 0.5, fontSize: 15, bold: true, align: "center", valign: "middle" });
s.addShape(pres.ShapeType.ellipse, { x: 2.75, y: 5.95, w: 0.6, h: 0.6, fill: { color: C.accent5 }, line: { type: "none" }, objectName: "Presenter dot" });
text(s, "Presented by:", { x: 3.6, y: 5.85, w: 9.1, h: 0.38, fontSize: 16, bold: true, valign: "middle" });
text(s, "Maryam Fatima (583429)  ·  Rabia Luqman (582753)  ·  Saida Ahmadi (624145)", { x: 3.6, y: 6.25, w: 9.1, h: 0.38, fontSize: 16, valign: "middle" });
text(s, "Instructor: Muhammad Naseer Bajwa  ·  SEECS, NUST", { x: 3.6, y: 6.72, w: 9.1, h: 0.34, fontSize: 14, color: C.text2, valign: "middle" });
s.addNotes("Good morning. We are Maryam, Rabia and Saida. Our question: how much of Lahore's winter PM2.5 is smoke from crop fires, and how much is the city's own pollution trapped by the weather? I will present the problem and the data, Rabia the pipeline and the results, and Saida the evaluation and the limitation.");

s = content(SEC1, M, "Two explanations compete for Lahore's smog");
card(s, 0.6, 1.6, 5.9, 2.0, "Smoke card");
dot(s, 0.85, 1.85, "1", C.accent1);
text(s, "Smoke", { x: 1.6, y: 1.85, w: 4.6, h: 0.5, fontSize: 22, bold: true, color: C.accent1, valign: "middle" });
text(s, "Rice-stubble fires in Indian and Pakistani Punjab send smoke into the city.", { x: 1.6, y: 2.45, w: 4.6, h: 0.95, fontSize: 16 });
card(s, 6.8, 1.6, 5.9, 2.0, "Stagnation card");
dot(s, 7.05, 1.85, "2", C.accent2);
text(s, "Stagnation", { x: 7.8, y: 1.85, w: 4.6, h: 0.5, fontSize: 22, bold: true, color: C.accent2, valign: "middle" });
text(s, "Traffic, industry and brick kilns emit all year; winter traps them under a shallow, calm boundary layer.", { x: 7.8, y: 2.45, w: 4.6, h: 0.95, fontSize: 16 });
stat(s, 0.6, 3.95, 3.8, "213 µg/m³", "Lahore's smog-season mean, 14 times the WHO 24-hour guideline", C.text1, "Stat PM");
stat(s, 4.75, 3.95, 3.8, "3.9% to 33%", "published fire contribution; neither is fitted to measured PM2.5", C.accent1, "Stat range");
stat(s, 8.9, 3.95, 3.8, "November", "fires, low boundary layers and weak winds all peak together", C.accent2, "Stat November");
text(s, "The risk: a model can credit fires with what the season does.", { x: 0.6, y: 6.05, w: 12.1, h: 0.45, fontSize: 18, italic: true, color: C.text2 });
s.addNotes("There are two explanations for Lahore's smog: smoke from stubble burning, or the city's own emissions trapped by winter weather. Published estimates of the fire contribution run from 3.9 to 33 percent, and neither is fitted to measured PM2.5. The difficulty, which was also the feedback on our mid-term report, is that burning and stagnant weather peak in the same weeks. So a model can credit fires with what the season does.\n\n[Source for Q&A: 213 µg/m³ from results/final/spring_context.csv; 3.9% and 33% are references 1 and 2 of the paper]");

s = content(SEC1, M, "Data and success metric");
const dcols = [
  ["PM2.5 target", "2,620", "smog-season station-days, reference-grade monitors in four cities, six winters", C.text1],
  ["Fires", "932,477", "VIIRS satellite detections on cropland, kept from 4.59 million", C.accent1],
  ["Weather", "9 inputs", "ERA5: boundary-layer height, wind, humidity, temperature, rain", C.accent2],
];
dcols.forEach(([head, big, body, col], i) => {
  const x = 0.6 + i * 4.15;
  card(s, x, 1.55, 3.85, 2.75, "Data card " + head);
  text(s, head, { x: x + 0.3, y: 1.7, w: 3.25, h: 0.4, fontSize: 16, bold: true, color: C.text2 });
  text(s, big, { x: x + 0.3, y: 2.1, w: 3.25, h: 0.85, fontSize: 44, bold: true, color: col, fontFace: THEME.headFontFace, valign: "middle" });
  text(s, body, { x: x + 0.3, y: 3.05, w: 3.25, h: 1.1, fontSize: 15 });
});
card(s, 0.6, 4.6, 12.1, 2.0, "Metric card");
dot(s, 0.85, 4.82, "✓", C.accent3);
text(s, "Success metric", { x: 1.6, y: 4.82, w: 6, h: 0.55, fontSize: 20, bold: true, valign: "middle" });
bullets(s, [
  "Held-out R² and RMSE on log PM2.5, leaving one whole winter out, against two baselines: weekly climatology and persistence",
  "The fire share must pass five tests fixed in code before the results (placebo, lag decay, control city, gradient, skill)",
], { x: 0.9, y: 5.45, w: 11.6, h: 1.05, fontSize: 15 });
s.addNotes("We joined three public sources: daily PM2.5 from reference-grade monitors at the US diplomatic posts in four cities, satellite fire detections kept only on cropland, and ERA5 weather. That gives 2,620 station-days over six smog seasons. Karachi, a thousand kilometres from the rice belt, is our control city. We model the log of PM2.5 because the raw values are strongly right-skewed. Our success metric is held-out R squared and RMSE on log PM2.5, leaving one whole winter out at a time, compared with two baselines: weekly climatology and persistence. And the fire share has to pass five tests that we fixed in code before seeing results. Over to Rabia.\n\n[Source for Q&A: src/01_pm25.py, src/02_fires.py, src/05_merge.py and the log_*.csv row counts in data/interim; tests defined at the top of src/10_validity_tests.py]");

// ================================================================ Rabia: main results
const R = "Rabia Luqman", SEC2 = "Pipeline and results (Rabia)";
pres.addSection({ title: SEC2 });

s = content(SEC2, R, "Approach: a pipeline with a built-in placebo");
[["Clean", "hourly PM2.5 to daily means"], ["Filter", "satellite fires on cropland"], ["Extract", "ERA5 weather at each monitor"],
 ["Build", "upwind fire features and downwind twins"], ["Fit", "ridge, random forest, LightGBM"], ["Test", "fire share, placebo and checks"]].forEach(([h2, body], i) => {
  const x = 0.6 + i * 2.06;
  card(s, x, 1.6, 1.8, 2.6, "Stage " + h2);
  dot(s, x + 0.2, 1.8, String(i + 1), i < 3 ? C.accent1 : C.accent2);
  text(s, h2, { x: x + 0.2, y: 2.5, w: 1.45, h: 0.5, fontSize: 20, bold: true, valign: "middle" });
  text(s, body, { x: x + 0.2, y: 3.05, w: 1.45, h: 1.0, fontSize: 15 });
  if (i < 5) slide_arrow(s, x + 1.83, 2.8);
});
bullets(s, [
  "The twin: every upwind fire feature has a downwind copy. Downwind smoke moves away, so any effect it shows is confounding",
  "Why these models: ridge gives one readable coefficient per fire feature for the placebo; trees capture interactions with weather",
  "Why this split: neighbouring days are correlated, so we hold out whole winters. A random split would leak",
  "Libraries: pandas, scikit-learn, LightGBM, SHAP",
], { x: 0.6, y: 4.45, w: 12.1, h: 2.4, fontSize: 16 });
s.addNotes("Thank you, Maryam. Our approach is one pipeline in Python, built with pandas, scikit-learn, LightGBM and SHAP. We clean the PM2.5, filter the fires, extract the weather, build the features, fit three models, and then attribute and test. Three choices matter. First, for every upwind fire feature we build a twin from the opposite sector. Downwind smoke moves away from the city, so any effect it shows is confounding. That is our placebo. Second, we use ridge because it gives one readable coefficient per feature, which the placebo needs, and tree models because fires may matter more under a shallow boundary layer. Third, we hold out whole winters, because neighbouring days are correlated and a random split would leak. The fire share is the predicted PM2.5 that disappears when upwind fires are set to zero.\n\n[Source for Q&A: features in src/04_features.py; models, grids and the inner tuning loop in src/common.py (GRID, tune); leave-one-season-out in src/06_models.py; fire share in src/07_attribution.py]");

s = content(SEC2, R, "Weather explains 70%, yet fires get 15 to 20%");
const MODELS = ["Climatology", "Persistence", "Ridge", "Random forest", "LightGBM"];
s.addChart(pres.charts.BAR, [
  { name: "Baseline or weather only", labels: MODELS, values: [0.525, 0.690, 0.578, 0.698, 0.690] },
  { name: "Plus 24 fire features", labels: MODELS, values: [null, null, 0.589, 0.700, 0.692] },
], Object.assign({}, CHART, {
  x: 0.6, y: 1.55, w: 7.3, h: 5.2, barDir: "col", barGrouping: "clustered", barGapWidthPct: 50,
  chartColors: [H.accent2, H.accent1], showLegend: true, legendPos: "b", showTitle: true, title: "Held-out R² on log PM2.5 (mean over six winters)",
  valAxisMinVal: 0, valAxisMaxVal: 0.8, valAxisMajorUnit: 0.2, dataLabelFormatCode: "0.000", dataLabelPosition: "outEnd", dataLabelFontSize: 11,
}));
stat(s, 8.2, 1.55, 4.5, "+0.002", "change in R² when 24 fire features are added (tree models)", C.accent2, "Stat fires add");
stat(s, 8.2, 3.4, 4.5, "15 to 20%", "of Lahore's PM2.5 credited to fires (LightGBM 14.7%, ridge 19.7%)", C.accent1, "Stat Lahore share");
stat(s, 8.2, 5.25, 4.5, "8.5%", "credited to Karachi, the control city, where we expected zero", C.accent4, "Stat Karachi");
s.addNotes("Here are the results against the baselines. On winters the models never saw, random forest and LightGBM reach an R squared of about 0.70 from weather and calendar alone. That beats climatology at 0.53 and only ties persistence at 0.69, because our models deliberately do not use yesterday's PM2.5. Adding all 24 fire features changes R squared by 0.002. Yet when we set fires to zero, the models remove 15 to 20 percent of Lahore's PM2.5, and Karachi, the control city, gets 8.5 percent where we expected zero. So part of this share is the season, not smoke.\n\n[Source for Q&A: results/loso_scores_pooled.csv from src/06_models.py; shares in results/fire_share_three_estimators.csv from src/07_attribution.py]");

s = content(SEC2, R, "Four cities, one winter: smog without smoke");
const hi = (t, o) => Object.assign({ t, fill: true, bold: true }, o || {});
grid(s, 0.6, 1.55, [1.7, 1.4, 1.6, 1.6, 1.3], [0.8, 0.6, 0.6, 0.6, 0.6], [
  ["City", "PM2.5 (µg/m³)", "Boundary layer (m)", "Upwind fires per day", "Fire share (%)"],
  [{ t: "Lahore", bold: true }, "213", "274", "23.8", { t: "14.7", bold: true, color: C.accent1 }],
  [{ t: "Islamabad", bold: true }, "82", "231", "2.6", "1.0"],
  [hi("Peshawar"), hi("130"), hi("266"), hi("1.0"), hi("0.6")],
  [{ t: "Karachi", bold: true }, "79", "427", "5.8", "8.5"],
], "Cross-city table");
card(s, 8.6, 1.55, 4.1, 3.25, "Peshawar card");
text(s, "Peshawar", { x: 8.85, y: 1.7, w: 3.6, h: 0.5, fontSize: 22, bold: true, color: C.accent2, valign: "middle" });
text(s, "130 µg/m³", { x: 8.85, y: 2.2, w: 3.6, h: 0.8, fontSize: 40, bold: true, fontFace: THEME.headFontFace, valign: "middle" });
text(s, "Lahore's shallow boundary layer, almost no upwind fires, and still nearly nine times the guideline.", { x: 8.85, y: 3.1, w: 3.6, h: 1.5, fontSize: 16 });
text(s, "Same season, different fires: winter trapping alone produces severe smog, and the fire share falls with distance from the burning belt.",
  { x: 0.6, y: 5.2, w: 12.1, h: 0.9, fontSize: 18, italic: true, color: C.text2 });
s.addNotes("This slide answers the mid-term comment most directly. The four cities share the winter but not the fires. Peshawar has a boundary layer as shallow as Lahore's and almost no upwind fires, yet it averages 130 micrograms, nearly nine times the guideline. So winter trapping alone produces severe smog. And the fire share falls from 15 percent in Lahore to about 1 percent in the north. A model that only read the season would give every city a similar share. Over to Saida.\n\n[Source for Q&A: PM2.5, boundary layer and fires per day in results/final/spring_context.csv from src/14_spring_test.py; shares in results/fire_share_three_estimators.csv]");

// ================================================================ Saida: confounding, errors, limits, conclusion
const A = "Saida Ahmadi", SEC3 = "Evaluation and conclusion (Saida)";
pres.addSection({ title: SEC3 });

s = content(SEC3, A, "Tests set in advance: 3 pass, 4 fail");
const V = (v) => ({ t: v, bold: true, color: v === "PASS" ? C.accent3 : C.accent4 });
const L = (v) => ({ t: v, align: "left" });
grid(s, 0.6, 1.55, [2.6, 3.3, 1.0], 0.55, [
  ["Test", L("Result"), "Verdict"],
  ["Placebo, 150 to 300 km", L("up − down +0.059 [0.027, 0.098]"), V("PASS")],
  ["Placebo, 50 to 150 km", L("+0.036 [−0.002, 0.072]"), V("FAIL")],
  ["Placebo, 0 to 50 km", L("downwind fires look harmful"), V("FAIL")],
  ["Lag decay", L("intervals include zero"), V("FAIL")],
  ["Control city", L("Karachi 8.1%, limit was 5%"), V("FAIL")],
  ["Distance gradient", L("Lahore 14.9% against 1.0%"), V("PASS")],
  ["Skill", L("RMSE change −0.001"), V("PASS")],
], "Validity tests");
s.addImage({ path: FIG("fig_placebo.png"), x: 7.8, y: 1.55, w: 4.9, h: 2.95, altText: "Ridge coefficients of upwind fires and their downwind placebo by ring and lag" });
text(s, "Upwind fires beat their downwind twins only in the 150 to 300 km ring, where the rice belt lies, at lags of 0 and 1 day.",
  { x: 7.8, y: 4.7, w: 4.9, h: 1.3, fontSize: 15, color: C.text2 });
s.addNotes("Thank you, Rabia. Rabia showed that even Karachi receives a fire share, so the share itself has to be tested. Of the tests fixed in advance, three pass and four fail, and we report them as they are. The important pass is the placebo in the 150 to 300 kilometre ring, where the rice belt lies: upwind fires raise PM2.5 more than their downwind twins. Close to the city the pattern reverses, and Karachi fails the control test. So there is a real transport signal, but the 15 percent also contains seasonal confounding.\n\n[Source for Q&A: results/validity_tests.csv from src/10_validity_tests.py]");

s = content(SEC3, A, "Lahore's share runs from 3% to 22%");
const specs = ["Main model", "No calendar", "Fire anomaly", "Per-city model", "Lagged PM2.5", "Spring burning", "Wind-identified"];
s.addChart(pres.charts.BAR, [
  { name: "LightGBM", labels: specs, values: [15.1, 19.0, 2.9, 11.6, 8.9, 13.3, null] },
  { name: "Ridge", labels: specs, values: [19.7, 20.9, 10.1, 22.4, 7.6, 21.4, 11.7] },
], Object.assign({}, CHART, {
  x: 0.6, y: 1.55, w: 7.4, h: 5.0, barDir: "bar", barGrouping: "clustered", barGapWidthPct: 45, catAxisOrientation: "maxMin",
  chartColors: [H.accent2, H.accent1], showLegend: true, legendPos: "b", showTitle: true, title: "Fire share of Lahore's PM2.5 (%)",
  valAxisMinVal: 0, valAxisMaxVal: 25, valAxisMajorUnit: 5, dataLabelFormatCode: "0.0", dataLabelPosition: "outEnd",
}));
const chk = [
  ["Future fires", "Fires on the next three days have no effect (+0.006, 0.000, −0.010), so the signal is not just the season."],
  ["Spring burning", "The signal returns in April and May under a 770 m boundary layer, without winter stagnation."],
  ["Wind-identified share", "12%, with a 95% interval of −4 to 25%. It cannot be told apart from zero."],
];
chk.forEach(([h2, body], i) => {
  const y = 1.55 + i * 1.7;
  card(s, 8.3, y, 4.4, 1.55, "Check " + h2);
  text(s, h2, { x: 8.5, y: y + 0.12, w: 4.0, h: 0.38, fontSize: 16, bold: true, color: i === 2 ? C.accent4 : C.accent3, valign: "middle" });
  text(s, body, { x: 8.5, y: y + 0.52, w: 4.0, h: 0.95, fontSize: 14 });
});
s.addNotes("So we ran six further checks, and the chart shows Lahore's share under each. It moves from 3 to 22 percent. Two checks support a real effect: fires on the next three days, which cannot have sent smoke, show nothing; and the signal returns in spring, without winter stagnation. But the share built only from wind direction is 12 percent, with an interval from minus 4 to 25. The effect exists, but its size is not pinned down.\n\n[Source for Q&A: results/confounding_checks.csv (src/12), and in results/final: station_specific_fire_shares.csv and lagged_pm25_sensitivity.csv (src/13), spring_skill_share.csv (src/14), future_fire_placebo.csv (src/15), wind_identified_share.csv (src/17)]");

s = content(SEC3, A, "At most a quarter, and where the model fails");
s.addImage({ path: FIG("fig_timeseries.png"), x: 0.6, y: 1.55, w: 7.4, h: 2.985, altText: "Lahore daily PM2.5 observed and predicted in two held-out winters" });
text(s, "Error pattern: over 1 to 20 November 2024 Lahore observed 371 µg/m³ against a predicted 204, while satellite fire counts were less than half the usual.",
  { x: 0.6, y: 4.7, w: 7.4, h: 0.8, fontSize: 14, color: C.text2 });
text(s, "Questions?", { x: 0.6, y: 5.85, w: 7.4, h: 0.5, fontSize: 22, bold: true, valign: "middle" });
[["Answer", "Fires contribute at most about a quarter of Lahore's seasonal PM2.5, possibly far less.", C.accent2],
 ["Limitation", "One afternoon satellite pass misses late burning, and burning overlaps with stagnation.", C.accent4],
 ["Next step", "Add a second fire sensor and trajectory-based exposure.", C.accent3]].forEach(([h2, body, col], i) => {
  const y = 1.55 + i * 1.75;
  card(s, 8.3, y, 4.4, 1.6, "Closing " + h2);
  text(s, h2, { x: 8.5, y: y + 0.12, w: 4.0, h: 0.4, fontSize: 18, bold: true, color: col, valign: "middle" });
  text(s, body, { x: 8.5, y: y + 0.58, w: 4.0, h: 0.95, fontSize: 14 });
});
s.addNotes("To conclude. Winter trapping explains most of the day-to-day variation, and fires contribute at most about a quarter of Lahore's seasonal PM2.5, possibly far less. Here is our main limitation, with evidence. In November 2024 the model predicted 204 micrograms against an observed 371, while the satellite saw less than half the usual fires. Either burning fell, or one afternoon overpass is missing late burning. Together with the overlap of burning and stagnation, this is why the size of the effect is not pinned down. Our next step is a second fire sensor and trajectory-based exposure. Thank you. We welcome questions.\n\n[Source for Q&A: results/worst_predicted_days.csv and results/residuals_by_station_month.csv from src/09_diagnostics.py; figure from paper/make_figures.py]");

// ---------------------------------------------------------------- backup, not presented: for questions on the implementation
const SEC4 = "Backup for Q&A";
pres.addSection({ title: SEC4 });
s = content(SEC4, "Backup", "Backup: leakage and overfitting guards");
bullets(s, [
  "Split: whole winters are held out (column season); a random split would put correlated neighbouring days in train and test",
  "Tuning: an inner leave-one-season-out loop on the five training winters picks the hyperparameters; the held-out winter is never seen",
  "Scaling and the weekly fire norms are fitted on the training winters only",
  "Overfitting check, train against held-out RMSE (log): random forest 0.18 vs 0.36, LightGBM 0.24 vs 0.37, ridge 0.40 vs 0.43",
  "Changing a choice: a larger ridge penalty shrinks the fire coefficients and the share; more leaves or deeper trees lower training error and widen the gap; a random split would inflate R²",
], { x: 0.6, y: 1.6, w: 12.1, h: 4.6, fontSize: 16 });
s.addNotes("[Not presented. Source for Q&A: grids and tune() in src/common.py; chosen values in results/tuned_hyperparameters.csv (ridge alpha 43 to 123 in the weather model); train and held-out errors in results/loso_train_vs_test.csv; learning curve in results/learning_curve.csv]");

(async () => {
  fs.mkdirSync("docs", { recursive: true });
  await pres.writeFile({ fileName: OUT });
  const skill = process.env.PPTX_SKILL_DIR;
  if (skill && fs.existsSync(path.join(skill, "scripts", "apply_theme.js"))) {
    await require(path.join(skill, "scripts", "apply_theme.js")).applyTheme(OUT, THEME);
    console.log("theme applied");
  } else console.log("PPTX_SKILL_DIR not set: stock Office theme colours kept");
  console.log(`wrote ${OUT} | slides ${cur}`);
  console.log(warnings.length ? "FIT WARNINGS:\n" + warnings.join("\n") : "fit check: no warnings");
})();
