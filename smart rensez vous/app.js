// State management
let state = {
    clients: JSON.parse(localStorage.getItem('clients')) || [],
    appointments: JSON.parse(localStorage.getItem('appointments')) || [],
    payments: JSON.parse(localStorage.getItem('payments')) || [],
    currentTab: 'clients'
};

function saveState() {
    localStorage.setItem('clients', JSON.stringify(state.clients));
    localStorage.setItem('appointments', JSON.stringify(state.appointments));
    localStorage.setItem('payments', JSON.stringify(state.payments));
}

function generateId() {
    return Math.random().toString(36).substr(2, 9);
}

// UI Elements
const appContent = document.getElementById('app-content');
const navBtns = document.querySelectorAll('.nav-btn');
const mainFab = document.getElementById('main-fab');
const modalContainer = document.getElementById('modal-container');
const modalBody = document.getElementById('modal-body');
const btnNotifications = document.getElementById('btn-notifications');

// Tab Switching
navBtns.forEach(btn => {
    btn.addEventListener('click', () => {
        navBtns.forEach(b => b.classList.remove('active'));
        btn.classList.add('active');
        state.currentTab = btn.dataset.tab;
        render();
    });
});

// Render logic
function render() {
    appContent.innerHTML = '';
    
    if (state.currentTab === 'clients') {
        renderClients();
    } else if (state.currentTab === 'appointments') {
        renderAppointments();
    } else if (state.currentTab === 'payments') {
        renderPayments();
    }
}

// --- Render Clients ---
function renderClients() {
    if (state.clients.length === 0) {
        appContent.innerHTML = `
            <div class="empty-state">
                <i class="ph ph-users"></i>
                <h3>Aucun client</h3>
                <p>Appuyez sur le bouton + pour ajouter votre premier client.</p>
            </div>
        `;
        return;
    }

    state.clients.forEach(client => {
        const div = document.createElement('div');
        div.className = 'card';
        div.innerHTML = `
            <div class="card-title">
                ${client.name}
            </div>
            <div class="card-subtitle">
                <i class="ph ph-phone"></i> ${client.phone || 'Non renseigné'}
            </div>
            ${client.address ? `<div class="card-subtitle"><i class="ph ph-map-pin"></i> ${client.address}</div>` : ''}
            ${client.notes ? `<div class="card-subtitle"><i class="ph ph-note"></i> ${client.notes}</div>` : ''}
            <div class="card-actions">
                ${client.phone ? `<a href="tel:${client.phone}" class="btn-small btn-call"><i class="ph ph-phone-call"></i> Appeler</a>` : ''}
                <button class="btn-small btn-edit" onclick="editClient('${client.id}')"><i class="ph ph-pencil"></i> Éditer</button>
                <button class="btn-small btn-delete" onclick="deleteClient('${client.id}')"><i class="ph ph-trash"></i></button>
            </div>
        `;
        appContent.appendChild(div);
    });
}

// --- Render Appointments ---
function renderAppointments() {
    if (state.appointments.length === 0) {
        appContent.innerHTML = `
            <div class="empty-state">
                <i class="ph ph-calendar-check"></i>
                <h3>Aucun rendez-vous</h3>
                <p>Appuyez sur le bouton + pour planifier un rendez-vous.</p>
            </div>
        `;
        return;
    }

    const sorted = [...state.appointments].sort((a, b) => new Date(a.date + 'T' + a.time) - new Date(b.date + 'T' + b.time));

    sorted.forEach(appt => {
        const client = state.clients.find(c => c.id === appt.clientId);
        const clientName = client ? client.name : 'Client supprimé';
        
        const today = new Date().toISOString().split('T')[0];
        const isToday = appt.date === today;

        const div = document.createElement('div');
        div.className = 'card';
        div.innerHTML = `
            <div class="card-title">
                ${clientName}
                ${isToday ? `<span class="badge warning">Aujourd'hui</span>` : ''}
            </div>
            <div class="card-subtitle" style="color: var(--primary); font-weight: 600; font-size: 1rem;">
                <i class="ph ph-clock"></i> ${formatDate(appt.date)} à ${appt.time}
            </div>
            ${appt.description ? `<div class="card-subtitle">${appt.description}</div>` : ''}
            <div class="card-actions">
                <button class="btn-small btn-edit" onclick="editAppointment('${appt.id}')"><i class="ph ph-pencil"></i> Éditer</button>
                <button class="btn-small btn-delete" onclick="deleteAppointment('${appt.id}')"><i class="ph ph-trash"></i></button>
            </div>
        `;
        appContent.appendChild(div);
    });
}

// --- Render Payments ---
function renderPayments() {
    if (state.payments.length === 0) {
        appContent.innerHTML = `
            <div class="empty-state">
                <i class="ph ph-currency-circle-dollar"></i>
                <h3>Aucun paiement</h3>
                <p>Appuyez sur le bouton + pour ajouter un suivi de paiement.</p>
            </div>
        `;
        return;
    }

    const sorted = [...state.payments].sort((a, b) => new Date(a.dueDate) - new Date(b.dueDate));

    sorted.forEach(payment => {
        const client = state.clients.find(c => c.id === payment.clientId);
        const clientName = client ? client.name : 'Client supprimé';
        
        const today = new Date().toISOString().split('T')[0];
        const isLate = !payment.paid && payment.dueDate < today;
        
        let statusBadge = '';
        if (payment.paid) {
            statusBadge = '<span class="badge success">Payé</span>';
        } else if (isLate) {
            statusBadge = '<span class="badge urgent">En retard</span>';
        } else {
            statusBadge = '<span class="badge warning">En attente</span>';
        }

        const div = document.createElement('div');
        div.className = 'card';
        div.innerHTML = `
            <div class="card-title">
                ${clientName}
                ${statusBadge}
            </div>
            <div class="card-subtitle" style="font-size: 1.2rem; font-weight: 700; color: var(--text-main);">
                ${payment.amount} €
            </div>
            <div class="card-subtitle">
                <i class="ph ph-calendar"></i> Échéance: ${formatDate(payment.dueDate)}
                ${payment.monthly ? ' (Mensuel)' : ''}
            </div>
            <div class="card-actions">
                <button class="btn-small ${payment.paid ? 'btn-edit' : 'btn-call'}" onclick="togglePaymentStatus('${payment.id}')">
                    <i class="ph ph-check-circle"></i> ${payment.paid ? 'Marquer non payé' : 'Marquer payé'}
                </button>
                <button class="btn-small btn-delete" onclick="deletePayment('${payment.id}')"><i class="ph ph-trash"></i></button>
            </div>
        `;
        appContent.appendChild(div);
    });
}

// Helpers
function formatDate(dateStr) {
    if(!dateStr) return '';
    const d = new Date(dateStr);
    return d.toLocaleDateString('fr-FR', { day: '2-digit', month: '2-digit', year: 'numeric' });
}

function openModal(html) {
    modalBody.innerHTML = html;
    modalContainer.classList.remove('hidden');
}

function closeModal() {
    modalContainer.classList.add('hidden');
}

modalContainer.addEventListener('click', (e) => {
    if (e.target === modalContainer) closeModal();
});

// FAB Click
mainFab.addEventListener('click', () => {
    if (state.currentTab === 'clients') {
        showClientForm();
    } else if (state.currentTab === 'appointments') {
        showAppointmentForm();
    } else if (state.currentTab === 'payments') {
        showPaymentForm();
    }
});

// Form Modals
window.showClientForm = function(id = null) {
    const client = id ? state.clients.find(c => c.id === id) : null;
    openModal(`
        <div class="modal-header">
            <h2>${client ? 'Modifier' : 'Nouveau'} Client</h2>
            <button type="button" class="icon-btn" style="color: var(--text-main)" onclick="closeModal()"><i class="ph ph-x"></i></button>
        </div>
        <form id="client-form">
            <div class="form-group">
                <label>Nom du client *</label>
                <input type="text" id="c-name" class="form-control" value="${client?.name || ''}" required>
            </div>
            <div class="form-group">
                <label>Numéro de téléphone</label>
                <input type="tel" id="c-phone" class="form-control" value="${client?.phone || ''}">
            </div>
            <div class="form-group">
                <label>Adresse</label>
                <input type="text" id="c-address" class="form-control" value="${client?.address || ''}">
            </div>
            <div class="form-group">
                <label>Notes / Motif</label>
                <textarea id="c-notes" class="form-control">${client?.notes || ''}</textarea>
            </div>
            <button type="submit" class="btn-primary">Enregistrer</button>
        </form>
    `);

    document.getElementById('client-form').onsubmit = (e) => {
        e.preventDefault();
        const data = {
            id: client ? client.id : generateId(),
            name: document.getElementById('c-name').value,
            phone: document.getElementById('c-phone').value,
            address: document.getElementById('c-address').value,
            notes: document.getElementById('c-notes').value
        };
        if (client) {
            state.clients = state.clients.map(c => c.id === id ? data : c);
        } else {
            state.clients.push(data);
        }
        saveState();
        closeModal();
        render();
    };
};

window.showAppointmentForm = function(id = null) {
    if (state.clients.length === 0) {
        alert("Veuillez d'abord ajouter un client.");
        closeModal();
        return;
    }

    const appt = id ? state.appointments.find(a => a.id === id) : null;
    const clientOptions = state.clients.map(c => 
        `<option value="${c.id}" ${appt && appt.clientId === c.id ? 'selected' : ''}>${c.name}</option>`
    ).join('');

    openModal(`
        <div class="modal-header">
            <h2>${appt ? 'Modifier' : 'Nouveau'} Rendez-vous</h2>
            <button type="button" class="icon-btn" style="color: var(--text-main)" onclick="closeModal()"><i class="ph ph-x"></i></button>
        </div>
        <form id="appt-form">
            <div class="form-group">
                <label>Client *</label>
                <select id="a-client" class="form-control" required>
                    ${clientOptions}
                </select>
            </div>
            <div class="form-group">
                <label>Date *</label>
                <input type="date" id="a-date" class="form-control" value="${appt?.date || ''}" required>
            </div>
            <div class="form-group">
                <label>Heure *</label>
                <input type="time" id="a-time" class="form-control" value="${appt?.time || ''}" required>
            </div>
            <div class="form-group">
                <label>Description</label>
                <input type="text" id="a-desc" class="form-control" value="${appt?.description || ''}">
            </div>
            <button type="submit" class="btn-primary">Enregistrer</button>
        </form>
    `);

    document.getElementById('appt-form').onsubmit = (e) => {
        e.preventDefault();
        const data = {
            id: appt ? appt.id : generateId(),
            clientId: document.getElementById('a-client').value,
            date: document.getElementById('a-date').value,
            time: document.getElementById('a-time').value,
            description: document.getElementById('a-desc').value,
            notifiedEve: false,
            notifiedDay: false
        };
        if (appt) {
            state.appointments = state.appointments.map(a => a.id === id ? {...a, ...data} : a);
        } else {
            state.appointments.push(data);
        }
        saveState();
        closeModal();
        render();
    };
};

window.showPaymentForm = function(id = null) {
    if (state.clients.length === 0) {
        alert("Veuillez d'abord ajouter un client.");
        closeModal();
        return;
    }

    const pay = id ? state.payments.find(p => p.id === id) : null;
    const clientOptions = state.clients.map(c => 
        `<option value="${c.id}" ${pay && pay.clientId === c.id ? 'selected' : ''}>${c.name}</option>`
    ).join('');

    openModal(`
        <div class="modal-header">
            <h2>${pay ? 'Modifier' : 'Nouveau'} Paiement</h2>
            <button type="button" class="icon-btn" style="color: var(--text-main)" onclick="closeModal()"><i class="ph ph-x"></i></button>
        </div>
        <form id="pay-form">
            <div class="form-group">
                <label>Client *</label>
                <select id="p-client" class="form-control" required>
                    ${clientOptions}
                </select>
            </div>
            <div class="form-group">
                <label>Montant (€) *</label>
                <input type="number" step="0.01" id="p-amount" class="form-control" value="${pay?.amount || ''}" required>
            </div>
            <div class="form-group">
                <label>Date d'échéance *</label>
                <input type="date" id="p-date" class="form-control" value="${pay?.dueDate || ''}" required>
            </div>
            <div class="form-group" style="display: flex; align-items: center; gap: 8px;">
                <input type="checkbox" id="p-monthly" ${pay?.monthly ? 'checked' : ''} style="width: 20px; height: 20px;">
                <label style="margin:0;">Répétition mensuelle automatique</label>
            </div>
            <button type="submit" class="btn-primary">Enregistrer</button>
        </form>
    `);

    document.getElementById('pay-form').onsubmit = (e) => {
        e.preventDefault();
        const data = {
            id: pay ? pay.id : generateId(),
            clientId: document.getElementById('p-client').value,
            amount: document.getElementById('p-amount').value,
            dueDate: document.getElementById('p-date').value,
            monthly: document.getElementById('p-monthly').checked,
            paid: pay ? pay.paid : false,
            notifiedEve: false,
            notifiedDay: false
        };
        if (pay) {
            state.payments = state.payments.map(p => p.id === id ? {...p, ...data} : p);
        } else {
            state.payments.push(data);
        }
        saveState();
        closeModal();
        render();
    };
};

window.editClient = showClientForm;
window.deleteClient = (id) => {
    if(confirm('Supprimer ce client ?')) {
        state.clients = state.clients.filter(c => c.id !== id);
        saveState();
        render();
    }
};

window.editAppointment = showAppointmentForm;
window.deleteAppointment = (id) => {
    if(confirm('Supprimer ce rendez-vous ?')) {
        state.appointments = state.appointments.filter(a => a.id !== id);
        saveState();
        render();
    }
};

window.togglePaymentStatus = (id) => {
    const pay = state.payments.find(p => p.id === id);
    if(pay) {
        pay.paid = !pay.paid;
        
        if (pay.paid && pay.monthly) {
            const nextDate = new Date(pay.dueDate);
            nextDate.setMonth(nextDate.getMonth() + 1);
            const nextDateStr = nextDate.toISOString().split('T')[0];
            
            state.payments.push({
                ...pay,
                id: generateId(),
                dueDate: nextDateStr,
                paid: false,
                notifiedEve: false,
                notifiedDay: false
            });
        }
        
        saveState();
        render();
    }
};

window.deletePayment = (id) => {
    if(confirm('Supprimer ce paiement ?')) {
        state.payments = state.payments.filter(p => p.id !== id);
        saveState();
        render();
    }
};

// --- Notifications ---
btnNotifications.addEventListener('click', async () => {
    if ("Notification" in window) {
        const perm = await Notification.requestPermission();
        if (perm === "granted") {
            alert("Notifications activées !");
        } else {
            alert("Vous avez refusé les notifications.");
        }
    } else {
        alert("Votre navigateur ne supporte pas les notifications.");
    }
});

// Periodic check for notifications
setInterval(() => {
    if (Notification.permission !== "granted") return;

    const todayObj = new Date();
    const today = todayObj.toISOString().split('T')[0];
    
    // Check appointments
    state.appointments.forEach(appt => {
        if (appt.date === today && !appt.notifiedDay) {
            const client = state.clients.find(c => c.id === appt.clientId);
            new Notification("Rendez-vous aujourd'hui !", {
                body: `Avec ${client ? client.name : 'Client'} à ${appt.time}`,
                icon: "data:image/svg+xml,<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 100 100'><text y='.9em' font-size='90'>📅</text></svg>"
            });
            appt.notifiedDay = true;
            saveState();
        }
    });

    // Check payments
    state.payments.forEach(pay => {
        if (!pay.paid && pay.dueDate === today && !pay.notifiedDay) {
            const client = state.clients.find(c => c.id === pay.clientId);
            new Notification("Paiement attendu aujourd'hui !", {
                body: `${client ? client.name : 'Client'} doit payer ${pay.amount} €`,
                icon: "data:image/svg+xml,<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 100 100'><text y='.9em' font-size='90'>💰</text></svg>"
            });
            pay.notifiedDay = true;
            saveState();
        }
    });
}, 1000 * 60); // Check every minute

// Initial render
render();
