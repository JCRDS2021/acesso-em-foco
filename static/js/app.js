// Máscara simples de WhatsApp: (41) 91234-5678
(function () {
  var campo = document.getElementById("whatsapp");
  if (!campo) return;
  campo.addEventListener("input", function () {
    var d = campo.value.replace(/\D/g, "").slice(0, 11);
    var t = d;
    if (d.length > 6) {
      var corte = d.length > 10 ? 7 : 6;
      t = "(" + d.slice(0, 2) + ") " + d.slice(2, corte) + "-" + d.slice(corte);
    } else if (d.length > 2) {
      t = "(" + d.slice(0, 2) + ") " + d.slice(2);
    }
    campo.value = t;
  });
})();

// PWA: registra o service worker (cache das telas essenciais)
if ("serviceWorker" in navigator) {
  window.addEventListener("load", function () {
    navigator.serviceWorker.register("/sw.js").catch(function () { /* sem suporte: o site segue normal */ });
  });
}
