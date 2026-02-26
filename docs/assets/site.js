(() => {
  const docRoot = document;
  const content = docRoot.querySelector(".doc-content");
  const jumpSelect = docRoot.querySelector("#sectionJump");
  const searchInput = docRoot.querySelector("#pageSearch");
  const results = docRoot.querySelector("#searchResults");
  const topButton = docRoot.querySelector("#backToTop");
  if (!content || !jumpSelect || !searchInput || !results || !topButton) return;

  const headings = Array.from(content.querySelectorAll("h2, h3"));
  const toolHeadings = Array.from(content.querySelectorAll("h3"));

  for (const heading of headings) {
    if (!heading.id) continue;
    const option = document.createElement("option");
    option.value = heading.id;
    const prefix = heading.tagName === "H3" ? "Tool" : "Section";
    option.textContent = `${prefix}: ${heading.textContent.trim()}`;
    jumpSelect.appendChild(option);
  }

  jumpSelect.addEventListener("change", (event) => {
    const id = event.target.value;
    if (!id) return;
    const target = docRoot.getElementById(id);
    if (target) {
      target.scrollIntoView({ behavior: "smooth", block: "start" });
    }
  });

  function renderResults(filtered) {
    results.innerHTML = "";
    if (!searchInput.value.trim()) {
      const tip = document.createElement("small");
      tip.textContent = "Type at least 2 characters to search tool names on this page.";
      results.appendChild(tip);
      return;
    }
    if (filtered.length === 0) {
      const empty = document.createElement("small");
      empty.textContent = "No tool names matched your query in this page.";
      results.appendChild(empty);
      return;
    }
    filtered.slice(0, 100).forEach((entry) => {
      const a = document.createElement("a");
      a.href = `#${entry.id}`;
      a.textContent = entry.textContent.trim();
      const meta = document.createElement("small");
      const section = entry.closest("section")?.querySelector("h2");
      meta.textContent = section ? `Category: ${section.textContent.trim()}` : "Tool entry";
      a.appendChild(meta);
      results.appendChild(a);
    });
  }

  searchInput.addEventListener("input", () => {
    const query = searchInput.value.trim().toLowerCase();
    if (query.length < 2) {
      renderResults([]);
      return;
    }
    const filtered = toolHeadings.filter((h) => h.id && h.textContent.toLowerCase().includes(query));
    renderResults(filtered);
  });

  renderResults([]);

  window.addEventListener("scroll", () => {
    if (window.scrollY > 500) {
      topButton.classList.add("visible");
    } else {
      topButton.classList.remove("visible");
    }
  });

  topButton.addEventListener("click", () => {
    window.scrollTo({ top: 0, behavior: "smooth" });
  });
})();
