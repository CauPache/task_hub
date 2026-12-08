document.addEventListener("DOMContentLoaded", function () {

    // =========================
    // FILTROS (COM PERSISTENCIA)
    // =========================
    const categoryFilter = document.getElementById("categoryFilter");
    const actionFilter = document.getElementById("actionFilter");
    const sourceFilter = document.getElementById("sourceFilter");
    const FILTER_STORAGE_KEY = "kanbanFilters";

    function readSavedFilters() {
        try {
            const raw = localStorage.getItem(FILTER_STORAGE_KEY);
            if (!raw) {
                return { category: "", action: "", source: "" };
            }
            const parsed = JSON.parse(raw);
            return {
                category: parsed.category || "",
                action: parsed.action || "",
                source: parsed.source || ""
            };
        } catch (error) {
            return { category: "", action: "", source: "" };
        }
    }

    function saveFilters() {
        localStorage.setItem(
            FILTER_STORAGE_KEY,
            JSON.stringify({
                category: categoryFilter.value,
                action: actionFilter.value,
                source: sourceFilter.value
            })
        );
    }

    function hasOption(select, value) {
        return [...select.options].some(option => option.value === value);
    }

    function applyFilters() {
        const selectedCategory = categoryFilter.value;
        const selectedAction = actionFilter.value;
        const selectedSource = sourceFilter.value;

        document.querySelectorAll(".task-card").forEach(card => {
            const cardCategories = card.dataset.category || "".split(";").map(v => v.trim()).filter(Boolean);
            const cardAction = card.dataset.action || "";
            const cardSource = card.dataset.source || "";


            const categoryMatch = !selectedCategory || cardCategories.includes(selectedCategory);
            const actionMatch = !selectedAction || cardAction === selectedAction;
            const sourceMatch = !selectedSource || cardSource === selectedSource;

            card.style.display = categoryMatch && actionMatch && sourceMatch ? "" : "none";
        });

        updateColumnCounts();
    }

    const savedFilters = readSavedFilters();
    if (hasOption(categoryFilter, savedFilters.category)) {
        categoryFilter.value = savedFilters.category;
    }
    if (hasOption(actionFilter, savedFilters.action)) {
        actionFilter.value = savedFilters.action;
    }
    if (hasOption(sourceFilter, savedFilters.source)) {
        sourceFilter.value = savedFilters.source;
    }
    applyFilters();

    [categoryFilter, actionFilter, sourceFilter].forEach(filter => {
        filter.addEventListener("change", function () {
            saveFilters();
            applyFilters();
        });
    });




    // =========================
    // CONFIG MENU
    // =========================
    const cardActions = [
        {
            label: "Ações avançadas",
            children: [
                { action: "action", value: "analysis", label: "Análisar atividade" },
                { action: "action", value: "answer", label: "Responder email" },
                { action: "action", value: "execute", label: "Executar ação" },
                { action: "action", value: "followup", label: "Cobrar responsável"}

            ]
        },
        {
            label: "Mover status",
            children: [
                { action: "status", value: "todo", label: "A Fazer" },
                { action: "status", value: "doing", label: "Em andamento" },
                { action: "status", value: "blocked", label: "Suspenso" },
                { action: "status", value: "done", label: "Concluído" }
            ]
        },
        {
            label: "Adiar para", type: "datepicker", action: "due_date"
        },
        {
            action: "archive",label: "Arquivar"
        },

    ];
    const menu = document.getElementById("cardContextMenu");
    let activeCard = null;


    // =========================
    // UTIL: esconder menu
    // =========================
    function hideMenu() {
        menu.hidden = true;
        activeCard = null;
    }

     // =========================
    // update contador colunas
    // =========================
    function updateColumnCounts() {
        document.querySelectorAll('.kanban-column').forEach(column => {
        const visibleCards = [...column.querySelectorAll('.task-card')]
            .filter(card => card.offsetParent !== null)
            .length;

            column.querySelector('.column-count').textContent = visibleCards;
        });
    }


    // =========================
    // função para click/datepicker do Menu
    // =========================
    async function executeTaskAction(card, action, value) {
    try {
        const response = await fetch(
            `/tasks/${card.dataset.taskId}/action`,
            {
                method: "POST",
                headers: {
                    "Content-Type": "application/json"
                },
                body: JSON.stringify({
                    action,
                    value
                })
            }
        );

        if (!response.ok) {
            throw new Error("Erro ao executar ação");
        }

        window.location.reload();

    } catch (err) {
        console.error(err);
        hideMenu();
        alert("Não foi possível executar a ação.");
    }
}

    // =========================
    // RENDER MENU (CORRIGIDO)
    // =========================
    function renderMenuItems(items, container, card) {

    items.forEach(option => {

        // =========================
        // CASO SUBMENU
        // =========================
        if (option.children) {

            const item = document.createElement("div");
            item.className = "menu-item";

            const label = document.createElement("div");
            label.textContent = option.label;

            const submenu = document.createElement("div");
            submenu.className = "submenu";

            const filteredChildren = option.children.filter(child => {
                if (child.action === "status") {
                    return child.value !== card.dataset.status;
                }
                if (child.action === "action") {
                    return child.value !== card.dataset.action;
                }
                return true;
            });

            if (filteredChildren.length === 0) {
                return;
            }

            renderMenuItems(filteredChildren, submenu, card);

            item.appendChild(label);
            item.appendChild(submenu);
            container.appendChild(item);

            return;
        }

        // =========================
        // CASO DATEPICKER
        // =========================
        if (option.type === "datepicker") {

            const item = document.createElement("div");
            item.className = "menu-item";

            const label = document.createElement("div");
            label.textContent = "📅 " + option.label;

            const input = document.createElement("input");
            input.type = "date";

            input.addEventListener("change", function () {
                executeTaskAction(
                    card,
                    option.action,
                    this.value
                );
            });

            item.appendChild(label);
            item.appendChild(input);
            container.appendChild(item);

            return;
        }

        // =========================
        // CASO ACTION NORMAL
        // =========================
        const item = document.createElement("div");
        item.className = "menu-item";

        const button = document.createElement("button");
        button.type = "button";
        button.textContent = option.label;

        button.addEventListener("click", function () {
            executeTaskAction(
                card,
                option.action,
                option.value
            );
        });

        item.appendChild(button);
        container.appendChild(item);
    });
}


    // =========================
    // SHOW MENU
    // =========================
    function showMenu(event, card) {
        event.preventDefault();
        activeCard = card;
        menu.innerHTML = "";
        renderMenuItems(cardActions, menu, card);
        menu.style.left = event.pageX + "px";
        menu.style.top = event.pageY + "px";
        menu.hidden = false;
    }


    // =========================
    // BIND CARDS
    // =========================
    document.querySelectorAll(".task-card").forEach(card => {
        card.addEventListener("contextmenu", event => showMenu(event, card));
    });


    // =========================
    // GLOBAL CLOSE EVENTS
    // =========================
    document.addEventListener("click", hideMenu);
    document.addEventListener("keydown", event => {
        if (event.key === "Escape") {
            hideMenu();
            closeComments();
        }
    });

    document.getElementById("commentsModal").addEventListener("click", function (e) {
        if (e.target === this) closeComments();
    });

});


// =========================
// COMMENTS MODAL
// =========================
let activeCommentTaskId = null;

function openComments(event, taskId) {
    event.stopPropagation();
    activeCommentTaskId = taskId;
    document.getElementById("commentsModal").hidden = false;
    loadComments(taskId);
}

function closeComments() {
    document.getElementById("commentsModal").hidden = true;
    activeCommentTaskId = null;
}

async function loadComments(taskId) {
    const list = document.getElementById("commentsList");
    list.innerHTML = '<p class="no-comments">Carregando...</p>';
    try {
        const resp = await fetch(`/tasks/${taskId}/comments`);
        const comments = await resp.json();
        if (comments.length === 0) {
            list.innerHTML = '<p class="no-comments">Nenhum comentário ainda.</p>';
        } else {
            list.innerHTML = comments.map(c => `
                <div class="comment-item">
                    <span class="comment-date">${new Date(c.created_at).toLocaleString("pt-BR")}</span>
                    <p class="comment-text">${escapeHtml(c.text)}</p>
                </div>
            `).join("");
            list.scrollTop = list.scrollHeight;
        }
    } catch (err) {
        list.innerHTML = '<p class="no-comments">Erro ao carregar comentários.</p>';
    }
}

async function submitComment() {
    const textarea = document.getElementById("newCommentText");
    const text = textarea.value.trim();
    if (!text || !activeCommentTaskId) return;

    const btn = document.querySelector(".comment-submit-btn");
    btn.disabled = true;

    try {
        await fetch(`/tasks/${activeCommentTaskId}/comments`, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ text })
        });
        textarea.value = "";
        await loadComments(activeCommentTaskId);

        // Update comment button badge on the card without full reload
        const card = document.querySelector(`[data-task-id="${activeCommentTaskId}"]`);
        if (card) {
            const badgeEl = card.querySelector(".comment-count-badge");
            if (badgeEl) {
                badgeEl.textContent = parseInt(badgeEl.textContent || "0") + 1;
            } else {
                const btn = card.querySelector(".comment-btn");
                if (btn) {
                    const badge = document.createElement("span");
                    badge.className = "comment-count-badge";
                    badge.textContent = "1";
                    btn.appendChild(badge);
                }
            }
        }
    } catch (err) {
        alert("Erro ao salvar comentário.");
    } finally {
        btn.disabled = false;
    }
}

function escapeHtml(text) {
    return text
        .replace(/&/g, "&amp;")
        .replace(/</g, "&lt;")
        .replace(/>/g, "&gt;")
        .replace(/"/g, "&quot;");
}