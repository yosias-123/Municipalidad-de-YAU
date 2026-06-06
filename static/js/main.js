/* =====================================================
   MUNICIPALIDAD PROVINCIAL DE YAU — main.js
   ===================================================== */

// ─── Sidebar toggle (admin) ──────────────────────────
function toggleSidebar() {
    const sidebar = document.getElementById('sidebar');
    if (sidebar) sidebar.classList.toggle('open');
}

// ─── Mobile menu toggle (ciudadano) ─────────────────
function toggleMobileMenu() {
    const menu = document.getElementById('mobileMenu');
    if (menu) menu.classList.toggle('open');
}

// ─── Auto-dismiss alerts ─────────────────────────────
document.addEventListener('DOMContentLoaded', function () {
    const alerts = document.querySelectorAll('.alert');
    alerts.forEach(function (alert) {
        setTimeout(function () {
            alert.style.transition = 'opacity .5s';
            alert.style.opacity = '0';
            setTimeout(function () { alert.remove(); }, 500);
        }, 4500);
    });

    // Urgencia visual feedback
    const urgencyBtns = document.querySelectorAll('.urgency-option input');
    urgencyBtns.forEach(function (input) {
        input.addEventListener('change', function () {
            const val = parseInt(this.value);
            urgencyBtns.forEach(function (inp) {
                const btn = inp.nextElementSibling;
                if (parseInt(inp.value) <= val) {
                    btn.style.background = val >= 4 ? '#fee2e2' : val >= 3 ? '#fef3c7' : '#d1fae5';
                    btn.style.borderColor = val >= 4 ? '#dc2626' : val >= 3 ? '#d97706' : '#059669';
                    btn.style.color = val >= 4 ? '#dc2626' : val >= 3 ? '#d97706' : '#059669';
                } else {
                    btn.style.background = '';
                    btn.style.borderColor = '';
                    btn.style.color = '';
                }
            });
        });
    });

    // Active urgency on load (default = 1)
    const checkedUrg = document.querySelector('.urgency-option input:checked');
    if (checkedUrg) checkedUrg.dispatchEvent(new Event('change'));

    // Confirm state changes
    const updateForm = document.querySelector('form[action*="actualizar"]');
    if (updateForm) {
        updateForm.addEventListener('submit', function (e) {
            const estado = this.querySelector('select[name="estado"]').value;
            if (estado === 'Rechazado') {
                if (!confirm('¿Estás seguro de RECHAZAR este trámite? Se notificará al ciudadano.')) {
                    e.preventDefault();
                }
            } else if (estado === 'Aprobado') {
                if (!confirm('¿Confirmas la APROBACIÓN de este trámite?')) {
                    e.preventDefault();
                }
            }
        });
    }

    // Toggle user active/inactive confirm
    document.querySelectorAll('form[action*="toggle"]').forEach(function (form) {
        form.addEventListener('submit', function (e) {
            if (!confirm('¿Confirmas cambiar el estado de este usuario?')) {
                e.preventDefault();
            }
        });
    });
});

// ─── Notification badge polling ──────────────────────
(function pollNotifications() {
    const badge = document.querySelector('.notif-badge');
    if (!badge) return;
    setInterval(function () {
        fetch('/api/notificaciones/count')
            .then(function (r) { return r.json(); })
            .then(function (data) {
                if (data.count > 0) {
                    badge.textContent = data.count;
                    badge.style.display = '';
                } else {
                    badge.style.display = 'none';
                }
            })
            .catch(function () {});
    }, 30000);
})();
