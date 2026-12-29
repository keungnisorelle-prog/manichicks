// 1. Le curseur de température pilote le poulailler
const curseur = document.getElementById("temp");
const zone = document.getElementById("poulailler");

curseur.addEventListener("input", () => {
  const t = Number(curseur.value);
  document.getElementById("valeur").textContent = t;
  zone.classList.toggle("chaud", t > 30);
  zone.classList.toggle("froid", t < 18);

  let message = "Tout va bien.";
  if (t > 35) message = "Alerte : il fait trop chaud !";
  else if (t > 30) message = "Le ventilateur démarre.";
  else if (t < 18) message = "Le chauffage démarre.";
  document.getElementById("etat").textContent = message;
});

// 2. Les étapes apparaissent l'une après l'autre quand on arrive dessus
const observateur = new IntersectionObserver((entrees) => {
  if (entrees[0].isIntersecting) {
    document.querySelectorAll("li").forEach((li, i) => {
      setTimeout(() => li.classList.add("visible"), i * 200);
    });
    observateur.disconnect();
  }
});
observateur.observe(document.querySelector("ol"));
