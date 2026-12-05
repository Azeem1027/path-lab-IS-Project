// Dashboard Vanilla JavaScript Controller

// Global state
let patientsList = [];
let bookingsList = [];
let resultsList = [];

// Initialize Dashboard
document.addEventListener('DOMContentLoaded', () => {
    // Read logged-in user
    const urlParams = new URLSearchParams(window.location.search);
    const username = urlParams.get('username') || sessionStorage.getItem('lab_user') || 'Staff';
    const userDisplay = document.getElementById('user-display');
    if (userDisplay) {
        userDisplay.textContent = username;
    }

    // Load initial data
    refreshAllData();
});

// Refresh all modules
async function refreshAllData() {
    await loadPatients();
    await loadBookings();
    await loadResults();
    updateStats();
}

// Switch between dashboard tabs
function switchDashTab(tabId) {
    document.querySelectorAll('.dash-module').forEach(el => el.classList.add('hidden'));
    document.querySelectorAll('.dash-nav-btn').forEach(el => el.classList.remove('active'));

    const activeModule = document.getElementById(`module-${tabId}`);
    const activeBtn = document.getElementById(`tab-btn-${tabId}`);

    if (activeModule) activeModule.classList.remove('hidden');
    if (activeBtn) activeBtn.classList.add('active');
}

// Show module-level alert
function showModuleAlert(elementId, message, type = 'success') {
    const el = document.getElementById(elementId);
    if (!el) return;
    el.className = `alert alert-${type}`;
    el.textContent = message;
    el.classList.remove('hidden');
    setTimeout(() => {
        el.classList.add('hidden');
    }, 4000);
}

// Update summary counters
function updateStats() {
    const countPatients = document.getElementById('stat-patients');
    const countBookings = document.getElementById('stat-bookings');
    const countResults = document.getElementById('stat-results');

    if (countPatients) countPatients.textContent = patientsList.length;
    if (countBookings) countBookings.textContent = bookingsList.length;
    if (countResults) countResults.textContent = resultsList.length;
}

// ==========================================
// 1. PATIENT MANAGEMENT MODULE
// ==========================================
async function loadPatients() {
    try {
        const res = await signedFetch('/patients');
        if (!res.ok) throw new Error('Failed to load patients');
        patientsList = await res.json();
        renderPatientsTable(patientsList);
        populatePatientDropdowns(patientsList);
        updateStats();
    } catch (err) {
        console.error('Error fetching patients:', err);
    }
}

function renderPatientsTable(patients) {
    const tbody = document.getElementById('patients-table-body');
    if (!tbody) return;

    if (!patients || patients.length === 0) {
        tbody.innerHTML = `<tr><td colspan="5" class="text-center text-muted">No patients registered yet. Add a patient above.</td></tr>`;
        return;
    }

    tbody.innerHTML = patients.map(p => {
        const dateStr = p.created_at ? new Date(p.created_at).toLocaleDateString() : 'N/A';
        return `
            <tr>
                <td><strong>#PT-${p.id}</strong></td>
                <td>${escapeHtml(p.name)}</td>
                <td><code>${escapeHtml(p.cnic)}</code></td>
                <td>${escapeHtml(p.contact)}</td>
                <td>${dateStr}</td>
            </tr>
        `;
    }).join('');
}

function populatePatientDropdowns(patients) {
    const dropdown = document.getElementById('booking-patient-id');
    if (!dropdown) return;

    if (!patients || patients.length === 0) {
        dropdown.innerHTML = `<option value="">-- No registered patients (Register first) --</option>`;
        return;
    }

    dropdown.innerHTML = `
        <option value="">-- Select Registered Patient --</option>
        ${patients.map(p => `<option value="${p.id}">#PT-${p.id}: ${escapeHtml(p.name)} (CNIC: ${escapeHtml(p.cnic)})</option>`).join('')}
    `;
}

async function handlePatientSubmit(e) {
    e.preventDefault();
    const nameInput = document.getElementById('patient-name');
    const cnicInput = document.getElementById('patient-cnic');
    const contactInput = document.getElementById('patient-contact');
    const submitBtn = document.getElementById('patient-submit-btn');

    const payload = {
        name: nameInput.value.trim(),
        cnic: cnicInput.value.trim(),
        contact: contactInput.value.trim()
    };

    if (!payload.name || !payload.cnic || !payload.contact) {
        showModuleAlert('patient-alert', 'Please complete all patient fields.', 'danger');
        return;
    }

    submitBtn.disabled = true;
    submitBtn.textContent = 'Registering...';

    try {
        const res = await signedFetch('/patients', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(payload)
        });

        if (!res.ok) {
            const errData = await res.json();
            throw new Error(errData.detail || 'Could not register patient');
        }

        const newPatient = await res.json();
        showModuleAlert('patient-alert', `Patient "${newPatient.name}" registered successfully (#PT-${newPatient.id})`, 'success');

        // Reset form
        nameInput.value = '';
        cnicInput.value = '';
        contactInput.value = '';

        // Refresh patients & dropdowns
        await loadPatients();
    } catch (err) {
        showModuleAlert('patient-alert', err.message, 'danger');
    } finally {
        submitBtn.disabled = false;
        submitBtn.textContent = 'Register Patient';
    }
}

// ==========================================
// 2. TEST BOOKING & SAMPLES MODULE
// ==========================================
async function loadBookings() {
    try {
        const res = await signedFetch('/bookings');
        if (!res.ok) throw new Error('Failed to load bookings');
        bookingsList = await res.json();
        renderBookingsTable(bookingsList);
        populateBookingDropdowns(bookingsList);
        updateStats();
    } catch (err) {
        console.error('Error fetching bookings:', err);
    }
}

function renderBookingsTable(bookings) {
    const tbody = document.getElementById('bookings-table-body');
    if (!tbody) return;

    if (!bookings || bookings.length === 0) {
        tbody.innerHTML = `<tr><td colspan="7" class="text-center text-muted">No test bookings yet. Book a test above.</td></tr>`;
        return;
    }

    tbody.innerHTML = bookings.map(b => {
        const dateStr = b.booking_date ? new Date(b.booking_date).toLocaleDateString() : 'N/A';
        const statusBadge = getStatusBadge(b.sample_status);
        return `
            <tr>
                <td><strong>#BK-${b.id}</strong></td>
                <td>${escapeHtml(b.patient_name || `Patient #${b.patient_id}`)}</td>
                <td><strong>${escapeHtml(b.test_name)}</strong></td>
                <td>${escapeHtml(b.sample_type)}</td>
                <td>${statusBadge}</td>
                <td>${dateStr}</td>
                <td>
                    <select class="status-select" onchange="handleStatusChange(${b.id}, this.value)">
                        <option value="Collected" ${b.sample_status === 'Collected' ? 'selected' : ''}>Collected</option>
                        <option value="In Progress" ${b.sample_status === 'In Progress' ? 'selected' : ''}>In Progress</option>
                        <option value="Completed" ${b.sample_status === 'Completed' ? 'selected' : ''}>Completed</option>
                    </select>
                </td>
            </tr>
        `;
    }).join('');
}

function populateBookingDropdowns(bookings) {
    const dropdown = document.getElementById('result-booking-id');
    if (!dropdown) return;

    if (!bookings || bookings.length === 0) {
        dropdown.innerHTML = `<option value="">-- No bookings available (Book a test first) --</option>`;
        return;
    }

    dropdown.innerHTML = `
        <option value="">-- Select Booked Sample --</option>
        ${bookings.map(b => `<option value="${b.id}">#BK-${b.id}: ${escapeHtml(b.patient_name || 'Patient')} - ${escapeHtml(b.test_name)} [${escapeHtml(b.sample_status)}]</option>`).join('')}
    `;
}

async function handleBookingSubmit(e) {
    e.preventDefault();
    const patientSelect = document.getElementById('booking-patient-id');
    const testSelect = document.getElementById('booking-test-name');
    const sampleSelect = document.getElementById('booking-sample-type');
    const statusSelect = document.getElementById('booking-sample-status');
    const submitBtn = document.getElementById('booking-submit-btn');

    const patientId = parseInt(patientSelect.value, 10);
    if (!patientId) {
        showModuleAlert('booking-alert', 'Please select a registered patient.', 'danger');
        return;
    }

    const payload = {
        patient_id: patientId,
        test_name: testSelect.value.trim(),
        sample_type: sampleSelect.value.trim(),
        sample_status: statusSelect.value
    };

    submitBtn.disabled = true;
    submitBtn.textContent = 'Booking...';

    try {
        const res = await signedFetch('/bookings', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(payload)
        });

        if (!res.ok) {
            const errData = await res.json();
            throw new Error(errData.detail || 'Could not create test booking');
        }

        const newBooking = await res.json();
        showModuleAlert('booking-alert', `Test "${newBooking.test_name}" booked for ${newBooking.patient_name} (#BK-${newBooking.id})`, 'success');

        await loadBookings();
    } catch (err) {
        showModuleAlert('booking-alert', err.message, 'danger');
    } finally {
        submitBtn.disabled = false;
        submitBtn.textContent = 'Book Lab Test';
    }
}

async function handleStatusChange(bookingId, newStatus) {
    try {
        const res = await signedFetch(`/bookings/${bookingId}/status`, {
            method: 'PATCH',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ sample_status: newStatus })
        });

        if (!res.ok) throw new Error('Status update failed');
        await loadBookings();
        showModuleAlert('booking-alert', `Sample #BK-${bookingId} status updated to "${newStatus}"`, 'success');
    } catch (err) {
        showModuleAlert('booking-alert', err.message, 'danger');
    }
}

// ==========================================
// 3. RESULTS ENTRY MODULE
// ==========================================
async function loadResults() {
    try {
        const res = await signedFetch('/results');
        if (!res.ok) throw new Error('Failed to load test results');
        resultsList = await res.json();
        renderResultsTable(resultsList);
        updateStats();
    } catch (err) {
        console.error('Error fetching results:', err);
    }
}

function renderResultsTable(results) {
    const tbody = document.getElementById('results-table-body');
    if (!tbody) return;

    if (!results || results.length === 0) {
        tbody.innerHTML = `<tr><td colspan="7" class="text-center text-muted">No test results entered yet. Record findings above.</td></tr>`;
        return;
    }

    tbody.innerHTML = results.map(r => {
        const dateStr = r.recorded_at ? new Date(r.recorded_at).toLocaleDateString() : 'N/A';
        const valueDisplay = r.unit ? `${escapeHtml(r.result_value)} ${escapeHtml(r.unit)}` : escapeHtml(r.result_value);
        return `
            <tr>
                <td><strong>#RES-${r.id}</strong></td>
                <td>#BK-${r.booking_id}</td>
                <td>${escapeHtml(r.patient_name || 'N/A')}</td>
                <td><strong>${escapeHtml(r.test_name || 'N/A')}</strong></td>
                <td><span class="result-val">${valueDisplay}</span></td>
                <td><small class="text-muted">${escapeHtml(r.reference_range || 'N/A')}</small></td>
                <td>${escapeHtml(r.remarks || 'None')}</td>
            </tr>
        `;
    }).join('');
}

async function handleResultSubmit(e) {
    e.preventDefault();
    const bookingSelect = document.getElementById('result-booking-id');
    const valueInput = document.getElementById('result-value');
    const unitInput = document.getElementById('result-unit');
    const rangeInput = document.getElementById('result-range');
    const remarksInput = document.getElementById('result-remarks');
    const submitBtn = document.getElementById('result-submit-btn');

    const bookingId = parseInt(bookingSelect.value, 10);
    if (!bookingId) {
        showModuleAlert('result-alert', 'Please select a booked sample.', 'danger');
        return;
    }

    if (!valueInput.value.trim()) {
        showModuleAlert('result-alert', 'Please enter a test result value.', 'danger');
        return;
    }

    const payload = {
        booking_id: bookingId,
        result_value: valueInput.value.trim(),
        unit: unitInput.value.trim(),
        reference_range: rangeInput.value.trim(),
        remarks: remarksInput.value.trim()
    };

    submitBtn.disabled = true;
    submitBtn.textContent = 'Saving Result...';

    try {
        const res = await signedFetch('/results', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(payload)
        });

        if (!res.ok) {
            const errData = await res.json();
            throw new Error(errData.detail || 'Could not record test result');
        }

        const newResult = await res.json();
        showModuleAlert('result-alert', `Result recorded for Booking #BK-${newResult.booking_id} (${newResult.test_name})`, 'success');

        // Reset inputs
        valueInput.value = '';
        unitInput.value = '';
        rangeInput.value = '';
        remarksInput.value = '';

        // Refresh results & bookings (booking status is now Completed)
        await loadResults();
        await loadBookings();
    } catch (err) {
        showModuleAlert('result-alert', err.message, 'danger');
    } finally {
        submitBtn.disabled = false;
        submitBtn.textContent = 'Record Test Result';
    }
}

// Utility: Badge generator
function getStatusBadge(status) {
    if (status === 'Completed') {
        return `<span class="badge badge-completed">Completed</span>`;
    } else if (status === 'In Progress') {
        return `<span class="badge badge-inprogress">In Progress</span>`;
    } else {
        return `<span class="badge badge-collected">Collected</span>`;
    }
}

// Utility: HTML Escape
function escapeHtml(str) {
    if (!str) return '';
    return String(str)
        .replace(/&/g, '&amp;')
        .replace(/</g, '&lt;')
        .replace(/>/g, '&gt;')
        .replace(/"/g, '&quot;')
        .replace(/'/g, '&#039;');
}

// Logout handler
function handleLogout() {
    sessionStorage.removeItem('lab_user');
    window.location.href = '/';
}

