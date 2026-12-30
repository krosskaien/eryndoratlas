"use strict";
const input = document.getElementById("atlas-search");
const results = document.getElementById("search-results");
const index = window.ATLAS_INDEX || [];
function search() {
  const words = input.value.toLocaleLowerCase().trim().split(/\s+/).filter(Boolean);
  results.replaceChildren();
  if (!words.length) { results.hidden = true; return; }
  const matches = index.map(page => {
    const title = page.title.toLowerCase(), text = page.text.toLowerCase();
    if (!words.every(word => (title + " " + text).includes(word))) return null;
    return {page, rank: words.reduce((n,word) => n + (title.includes(word) ? 5 : 1),0)};
  }).filter(Boolean).sort((a,b) => b.rank - a.rank || a.page.title.localeCompare(b.page.title));
  for (const {page} of matches.slice(0,15)) {
    const a = document.createElement("a");
    a.href = page.url;
    a.textContent = page.title;
    const category = document.createElement("span");
    category.textContent = page.category;
    a.append(category);
    results.append(a);
  }
  if (!matches.length) {const p = document.createElement("p");p.textContent = "No matching articles.";results.append(p);}
  results.hidden = false;
}
input.addEventListener("input", search);
input.addEventListener("focus", search);
input.addEventListener("keydown", event => {
  if (event.key === "Escape") {results.hidden = true;input.blur();}
  if (event.key === "Enter" && !results.hidden) {const first=results.querySelector("a");if(first) location.href=first.href;}
  if(event.key==="ArrowDown") {const first=results.querySelector("a");if(first){event.preventDefault();first.focus();}}
});
document.addEventListener("click", event => {if(!event.target.closest(".search-wrap")) results.hidden = true;});
document.addEventListener("keydown", event => {if(event.key === "/" && !event.target.matches("input,textarea,[contenteditable]")) {event.preventDefault();input.focus();}});
const menu = document.querySelector(".menu-button");
const sidebar = document.getElementById("sidebar");
menu.addEventListener("click", () => {const open=sidebar.classList.toggle("open");menu.setAttribute("aria-expanded", String(open));});
