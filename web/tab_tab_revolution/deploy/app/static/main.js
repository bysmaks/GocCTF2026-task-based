(() => {
  const counters = [...document.querySelectorAll("[data-counter]")];
  for (const counter of counters) {
    const target = Number(counter.dataset.counter || "0");
    let current = 0;
    const step = Math.max(1, Math.floor(target / 80));
    const timer = setInterval(() => {
      current = Math.min(target, current + step);
      counter.textContent = current.toLocaleString("en-US");
      if (current >= target) {
        clearInterval(timer);
      }
    }, 35);
  }

  const lamps = [...document.querySelectorAll(".lamp")];
  if (lamps.length) {
    setInterval(() => {
      for (const lamp of lamps) {
        lamp.classList.toggle("lamp-blast");
      }
    }, 900);
  }

  const stickers = [...document.querySelectorAll(".sticker")];
  if (stickers.length) {
    setInterval(() => {
      stickers.forEach((sticker, index) => {
        sticker.style.transform = `rotate(${((Date.now() / 30 + index * 27) % 18) - 9}deg) scale(${1 + ((index + 1) % 3) * 0.04})`;
      });
    }, 120);
  }
})();
