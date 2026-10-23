// ContractIQ Minimal Vanilla JavaScript (Optional enhancements)

document.addEventListener("DOMContentLoaded", () => {
    // 1. Drag & Drop File Upload Handling
    const dropZone = document.getElementById("dropZone");
    const fileInput = document.getElementById("contractFile");
    const feedback = document.getElementById("fileSelectionFeedback");

    if (dropZone && fileInput) {
        dropZone.addEventListener("click", () => fileInput.click());

        ["dragenter", "dragover"].forEach(evt => {
            dropZone.addEventListener(evt, (e) => {
                e.preventDefault();
                e.stopPropagation();
                dropZone.classList.add("dragover");
            });
        });

        ["dragleave", "drop"].forEach(evt => {
            dropZone.addEventListener(evt, (e) => {
                e.preventDefault();
                e.stopPropagation();
                dropZone.classList.remove("dragover");
            });
        });

        dropZone.addEventListener("drop", (e) => {
            if (e.dataTransfer.files && e.dataTransfer.files.length > 0) {
                fileInput.files = e.dataTransfer.files;
                updateFileNameDisplay(fileInput.files[0].name);
            }
        });

        fileInput.addEventListener("change", () => {
            if (fileInput.files && fileInput.files.length > 0) {
                updateFileNameDisplay(fileInput.files[0].name);
            }
        });

        function updateFileNameDisplay(name) {
            if (feedback) {
                feedback.textContent = `Selected: ${name}`;
            }
        }
    }

    // 2. Filter Buttons for Clause Cards
    const filterButtons = document.querySelectorAll(".filter-btn");
    const clauseCards = document.querySelectorAll(".clause-card");

    if (filterButtons.length > 0 && clauseCards.length > 0) {
        filterButtons.forEach(btn => {
            btn.addEventListener("click", () => {
                filterButtons.forEach(b => b.classList.remove("active"));
                btn.classList.add("active");

                const filter = btn.getAttribute("data-filter");
                clauseCards.forEach(card => {
                    if (filter === "all") {
                        card.style.display = "block";
                    } else {
                        const cardLabel = card.getAttribute("data-label");
                        card.style.display = (cardLabel === filter) ? "block" : "none";
                    }
                });
            });
        });
    }
});
