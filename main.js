document.addEventListener("DOMContentLoaded", function() {

    // ---------------------------
    // GENERIC CHATBOT INITIALIZER
    // ---------------------------
    function initChatbot(chatbotId, toggleId, inputId, sendBtnId, repliesId) {
        const toggle = document.getElementById(toggleId);
        const body = document.querySelector(`#${chatbotId} .chatbot-body`);
        const input = document.getElementById(inputId);
        const sendBtn = document.getElementById(sendBtnId);
        const replies = document.getElementById(repliesId);

        if(toggle && body && input && sendBtn && replies) {
            // Toggle open/close
            toggle.addEventListener("click", () => {
                body.style.display = body.style.display === "none" ? "flex" : "none";
            });

            // Send message function
            const sendMessage = () => {
                const msg = input.value.trim();
                if(msg === "") return;

                // User message
                const userP = document.createElement("p");
                userP.textContent = "💬 " + msg;
                userP.style.fontWeight = "bold";
                replies.appendChild(userP);
                replies.scrollTop = replies.scrollHeight;

                // Send to server
                fetch("/chatbot", {
                    method: "POST",
                    headers: { "Content-Type": "application/json" },
                    body: JSON.stringify({ msg })
                })
                .then(res => res.json())
                .then(data => {
                    const botP = document.createElement("p");
                    botP.textContent = "🤖 " + data.reply;
                    replies.appendChild(botP);
                    replies.scrollTop = replies.scrollHeight;
                    input.value = "";
                });
            };

            sendBtn.addEventListener("click", sendMessage);
            input.addEventListener("keypress", (e) => { if(e.key === "Enter") sendMessage(); });
        }
    }

    // ---------------------------
    // INITIALIZE CHATBOTS
    // ---------------------------
    initChatbot("userChatbot", "userChatbotToggle", "userChatMsg", "userSendChat", "userChatReplies");
    initChatbot("adminChatbot", "adminChatbotToggle", "adminChatMsg", "adminSendChat", "adminChatReplies");

    // ---------------------------
    // USER DASHBOARD CHART
    // ---------------------------
    const userChartElem = document.getElementById("expenseChart");
    if(userChartElem) {
        const rows = document.querySelectorAll("table tbody tr");
        const dataMap = {};
        rows.forEach(row => {
            const category = row.cells[1].innerText;
            const amount = parseFloat(row.cells[0].innerText);
            dataMap[category] = (dataMap[category] || 0) + amount;
        });

        const categories = Object.keys(dataMap);
        const amounts = Object.values(dataMap);

        new Chart(userChartElem, {
            type: 'bar',
            data: {
                labels: categories,
                datasets: [{
                    label: 'Expenses by Category',
                    data: amounts,
                    backgroundColor: [
                        'rgba(255, 99, 132, 0.7)',
                        'rgba(54, 162, 235, 0.7)',
                        'rgba(255, 206, 86, 0.7)',
                        'rgba(75, 192, 192, 0.7)',
                        'rgba(153, 102, 255, 0.7)',
                        'rgba(255, 159, 64, 0.7)',
                        'rgba(199, 199, 199, 0.7)'
                    ]
                }]
            },
            options: {
                responsive: true,
                plugins: { legend: { display: false } },
                scales: { y: { beginAtZero: true } }
            }
        });
    }

    // ---------------------------
    // ADMIN DASHBOARD CHART
    // ---------------------------
    const adminChartElem = document.getElementById("adminExpenseChart");
    if(adminChartElem) {
        fetch("/get_admin_expenses")
        .then(res => res.json())
        .then(data => {
            new Chart(adminChartElem, {
                type: 'pie',
                data: {
                    labels: data.categories,
                    datasets: [{
                        label: 'Expenses by Category',
                        data: data.amounts,
                        backgroundColor: [
                            'rgba(255, 99, 132, 0.7)',
                            'rgba(54, 162, 235, 0.7)',
                            'rgba(255, 206, 86, 0.7)',
                            'rgba(75, 192, 192, 0.7)',
                            'rgba(153, 102, 255, 0.7)',
                            'rgba(255, 159, 64, 0.7)',
                            'rgba(199, 199, 199, 0.7)'
                        ]
                    }]
                },
                options: { responsive: true }
            });
        });
    }
});
