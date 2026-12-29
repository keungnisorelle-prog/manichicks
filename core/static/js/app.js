// Demander confirmation avant de supprimer
document.querySelectorAll("[data-confirmer]").forEach((f) => {
  f.addEventListener("submit", (e) => {
    if (!confirm("Supprimer ? Les éléments liés seront aussi supprimés.")) e.preventDefault();
  });
});

// Temps réel : le tableau de bord se rafraîchit toutes les 10 secondes
const direct = document.getElementById("direct");
if (direct) {
  setInterval(async () => {
    const reponse = await fetch(location.href);
    const page = new DOMParser().parseFromString(await reponse.text(), "text/html");
    const neuf = page.getElementById("direct");
    if (neuf) direct.innerHTML = neuf.innerHTML;
  }, 10000);
}
