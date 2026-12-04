document.addEventListener("DOMContentLoaded", () => {
  // 1. Spoiler toggle nella sezione "Cosa resta"
  const spoilerBtn = document.querySelector("[data-spoiler-toggle]");
  const spoilerContent = document.querySelector("[data-spoiler-content]");
  if (spoilerBtn && spoilerContent) {
    spoilerBtn.addEventListener("click", () => {
      const hidden = spoilerContent.classList.toggle("is-hidden");
      spoilerBtn.textContent = hidden
        ? "Mostra lettura emotiva (contiene spoiler)"
        : "Nascondi lettura emotiva";
    });
  }

  // 2. Filtri e ordinamento Archivio
  const list = document.querySelector("[data-archive-list]");
  if (!list) return;

  const categorySelect = document.querySelector("#filter-category");
  const minRatingSelect = document.querySelector("#filter-rating");
  const sortSelect = document.querySelector("#filter-sort");
  const searchInput = document.querySelector("#filter-search");
  const countBadge = document.querySelector("[data-archive-count]");

  const rows = Array.from(list.querySelectorAll("[data-review-row]"));

  function applyFilters() {
    const category = categorySelect ? categorySelect.value : "all";
    const minRating = minRatingSelect ? parseFloat(minRatingSelect.value) : 0;
    const query = searchInput ? searchInput.value.trim().toLowerCase() : "";
    const sortBy = sortSelect ? sortSelect.value : "date-desc";

    const filtered = rows.filter((row) => {
      const rowCat = row.dataset.category || "";
      const rowRating = parseFloat(row.dataset.rating || "0");
      const rowSearch = (row.dataset.search || "").toLowerCase();

      if (category !== "all" && rowCat !== category) return false;
      if (rowRating < minRating) return false;
      if (query && !rowSearch.includes(query)) return false;
      return true;
    });

    filtered.sort((a, b) => {
      if (sortBy === "rating-desc") {
        return parseFloat(b.dataset.rating) - parseFloat(a.dataset.rating);
      }
      if (sortBy === "rating-asc") {
        return parseFloat(a.dataset.rating) - parseFloat(b.dataset.rating);
      }
      if (sortBy === "year-desc") {
        return parseInt(b.dataset.year, 10) - parseInt(a.dataset.year, 10);
      }
      return (b.dataset.date || "").localeCompare(a.dataset.date || "");
    });

    rows.forEach((row) => row.remove());
    filtered.forEach((row) => list.appendChild(row));

    if (countBadge) {
      countBadge.textContent = `${filtered.length} FILM`;
    }
  }

  [categorySelect, minRatingSelect, sortSelect].forEach((el) => {
    if (el) el.addEventListener("change", applyFilters);
  });
  if (searchInput) {
    searchInput.addEventListener("input", applyFilters);
  }
});
