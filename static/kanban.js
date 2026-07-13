document.addEventListener("DOMContentLoaded", function () {

    // =========================
    // FILTRO DE CATEGORIA
    // =========================
    const filter = document.getElementById("categoryFilter");
    filter.addEventListener("change", function () {
        const selected = this.value;
        document.querySelectorAll(".task-card").forEach(card => {
            const category = card.dataset.category || "";
            if (!selected || category === selected) {
                card.style.display = "";
            } else {
                card.style.display = "none";
            }
        });
        updateColumnCounts();
        //document.getElementById("actionFilter").dispatchEvent(new Event("change"));
    });


     // =========================
    // FILTRO DE AÇÃO
    // =========================
    const filter2 = document.getElementById("actionFilter");
    filter2.addEventListener("change", function () {
        const selected = this.value;
        console.log("select de ação")
        document.querySelectorAll(".task-card").forEach(card => {
            const action = card.dataset.action || "";
            if (!selected || action === selected) {
                card.style.display = "";
            } else {
                card.style.display = "none";
            }
        });
        updateColumnCounts();
        //document.getElementById("categoryFilter").dispatchEvent(new Event("change"));

    });

     // =========================
    // FILTRO DE SOURCE
    // =========================
    const filter3 = document.getElementById("sourceFilter");
    filter3.addEventListener("change", function () {
        const selected = this.value;
        console.log("select de source")
        document.querySelectorAll(".task-card").forEach(card => {
            const source = card.dataset.source || "";
            if (!selected || source === selected) {
                card.style.display = "";
            } else {
                card.style.display = "none";
            }
        });
        updateColumnCounts();
        //document.getElementById("categoryFilter").dispatchEvent(new Event("change"));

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
        console.log("update columns");
        document.querySelectorAll('.kanban-column').forEach(column => {
        const visibleCards = [...column.querySelectorAll('.task-card')]
            .filter(card => card.offsetParent !== null)
            .length;

            console.log(visibleCards)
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
        }
    });



});