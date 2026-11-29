// Client Controller: Unified Login & Patient Sign-Up

// Tab switcher (Sign In <-> Patient Sign Up)
function switchAuthTab(tab) {
    const loginForm = document.getElementById('form-login');
    const signupForm = document.getElementById('form-signup');
    const tabLogin = document.getElementById('tab-btn-login');
    const tabSignup = document.getElementById('tab-btn-signup');
    const alertBox = document.getElementById('auth-alert');

    alertBox.className = 'alert hidden';
    alertBox.textContent = '';

    if (tab === 'login') {
        loginForm.classList.remove('hidden');
        signupForm.classList.add('hidden');
        tabLogin.classList.add('active');
        tabSignup.classList.remove('active');
    } else {
        loginForm.classList.add('hidden');
        signupForm.classList.remove('hidden');
        tabLogin.classList.remove('active');
        tabSignup.classList.add('active');
    }
}

// Display alert message
function showAlert(message, type = 'danger') {
    const alertBox = document.getElementById('auth-alert');
    if (!alertBox) return;
    alertBox.className = `alert alert-${type}`;
    alertBox.textContent = message;
    alertBox.classList.remove('hidden');
}

// ==========================================
// 1. UNIFIED LOGIN (DOCTOR & PATIENT)
// ==========================================
async function handleUnifiedLogin(e) {
    e.preventDefault();
    const usernameInput = document.getElementById('login-username').value.trim();
    const passwordInput = document.getElementById('login-password').value;
    const btn = document.getElementById('btn-login');

    if (!usernameInput || !passwordInput) {
        showAlert('Please enter both username and password.');
        return;
    }

    btn.disabled = true;
    btn.textContent = 'Verifying Credentials...';

    try {
        const res = await signedFetch('/api/auth/login', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                username: usernameInput,
                password: passwordInput
            })
        });

        const data = await res.json();

        if (!res.ok) {
            showAlert(data.detail || 'Invalid username or password.');
        } else {
            // Check role and redirect to the corresponding portal
            if (data.role === 'doctor') {
                showAlert(`Welcome Dr. ${data.user.name}! Redirecting to Doctor Portal...`, 'success');
                sessionStorage.setItem('doctor_id', data.user.id);
                sessionStorage.setItem('doctor_name', data.user.name);
                setTimeout(() => {
                    window.location.href = `/doctor-dashboard?name=${encodeURIComponent(data.user.name)}`;
                }, 600);
            } else if (data.role === 'technician') {
                showAlert(`Welcome ${data.user.name} (Lab Technician)! Redirecting to Technician Portal...`, 'success');
                sessionStorage.setItem('technician_id', data.user.id);
                sessionStorage.setItem('technician_name', data.user.name);
                sessionStorage.setItem('technician_dept', data.user.department);
                setTimeout(() => {
                    window.location.href = `/technician-dashboard?name=${encodeURIComponent(data.user.name)}`;
                }, 600);
            } else if (data.role === 'patient') {
                showAlert(`Welcome ${data.user.name}! Redirecting to Patient Portal...`, 'success');
                sessionStorage.setItem('patient_id', data.user.id);
                sessionStorage.setItem('patient_name', data.user.name);
                sessionStorage.setItem('patient_cnic', data.user.cnic);
                setTimeout(() => {
                    window.location.href = `/patient-dashboard?id=${data.user.id}&name=${encodeURIComponent(data.user.name)}&cnic=${encodeURIComponent(data.user.cnic)}`;
                }, 600);
            } else {
                showAlert('Unrecognized role. Contact system administrator.');
            }
        }
    } catch (err) {
        showAlert('Network error connecting to pathology authentication server.');
    } finally {
        btn.disabled = false;
        btn.textContent = 'Sign In';
    }
}

// ==========================================
// 2. PATIENT SIGN-UP (PATIENTS ONLY)
// ==========================================
async function handlePatientSignUp(e) {
    e.preventDefault();
    const name = document.getElementById('signup-name').value.trim();
    const cnic = document.getElementById('signup-cnic').value.trim();
    const contact = document.getElementById('signup-contact').value.trim();
    const history = document.getElementById('signup-history').value.trim();
    const username = document.getElementById('signup-username').value.trim();
    const password = document.getElementById('signup-password').value;
    const btn = document.getElementById('btn-signup');

    btn.disabled = true;
    btn.textContent = 'Creating Account...';

    try {
        const res = await signedFetch('/api/auth/signup', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                name,
                cnic,
                contact,
                medical_history: history,
                username,
                password
            })
        });

        const data = await res.json();

        if (!res.ok) {
            showAlert(data.detail || 'Sign up failed. Please check your inputs.');
        } else {
            showAlert('Patient account created successfully! Redirecting to Patient Portal...', 'success');
            sessionStorage.setItem('patient_id', data.user.id);
            sessionStorage.setItem('patient_name', data.user.name);
            sessionStorage.setItem('patient_cnic', data.user.cnic);
            setTimeout(() => {
                window.location.href = `/patient-dashboard?id=${data.user.id}&name=${encodeURIComponent(data.user.name)}&cnic=${encodeURIComponent(data.user.cnic)}`;
            }, 600);
        }
    } catch (err) {
        showAlert('Network error while creating patient account.');
    } finally {
        btn.disabled = false;
        btn.textContent = 'Create Patient Account';
    }
}
