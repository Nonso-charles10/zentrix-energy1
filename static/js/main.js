function calculateLoad() {
    const bulbsEl = document.getElementById("bulbs");
    if (!bulbsEl) return;

    const bulbs = (parseInt(bulbsEl.value, 10) || 0) * 15;
    const fans = (parseInt(document.getElementById("fans").value, 10) || 0) * 75;
    const tvs = (parseInt(document.getElementById("tvs").value, 10) || 0) * 150;
    const fridges = (parseInt(document.getElementById("fridges").value, 10) || 0) * 250;
    const acs = (parseInt(document.getElementById("acs").value, 10) || 0) * 1100;

    const total = bulbs + fans + tvs + fridges + acs;
    document.getElementById("totalWatts").textContent = total.toLocaleString();

    let pkg = "Zentrix Lite 1.5kVA / 12V";
    let note = "Ideal for lighting, fans, TV, Wi-Fi, and light household electronics.";

    if (total > 4200) {
        pkg = "Zentrix Max 10kVA / 48V Commercial";
        note = "Built for multiple ACs, heavy appliances, offices, and large residences.";
    } else if (total > 2100) {
        pkg = "Zentrix Pro 5kVA / 48V Lithium";
        note = "Handles up to 2 Inverter ACs, freezer, fridge, and full home appliances.";
    } else if (total > 950) {
        pkg = "Zentrix Home 3.5kVA / 24V";
        note = "Great for 1 Inverter AC (1HP) or fridge/freezer plus everyday home loads.";
    }

    document.getElementById("recPackage").textContent = pkg;
    document.getElementById("recNote").textContent = note;

    const quoteBtn = document.getElementById("calcQuoteBtn");
    if (quoteBtn) {
        quoteBtn.href = "/contact?package=" + encodeURIComponent(pkg);
    }
}

document.addEventListener("DOMContentLoaded", calculateLoad);
