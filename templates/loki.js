const search = document.getElementById("search");

search.addEventListener("keyup", () => {
    const value = search.value.toLowerCase();
    const cards = document.querySelectorAll(".card");

    cards.forEach(card => {
        card.style.display =
            card.innerText.toLowerCase().includes(value) ?
            "block" :
            "none";
    });
});