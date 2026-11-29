const toggle = document.querySelector(".menu-toggle");
const menu = document.getElementById("menu-principal");
const label = toggle?.querySelector(".menu-toggle-label");

function setMenu(open) {
  if (!toggle || !menu) return;
  toggle.setAttribute("aria-expanded", String(open));
  menu.classList.toggle("is-open", open);
  if (label) label.textContent = open ? "Fechar menu" : "Abrir menu";
}

toggle?.addEventListener("click", () => {
  setMenu(toggle.getAttribute("aria-expanded") !== "true");
});

menu?.addEventListener("click", (event) => {
  if (event.target.closest("a")) setMenu(false);
});

document.addEventListener("keydown", (event) => {
  if (event.key === "Escape") setMenu(false);
});

const year = document.getElementById("ano");
if (year) year.textContent = String(new Date().getFullYear());
