// Client Controller: Unified Login (with Patient Email 2FA + CAPTCHA) & Patient Sign-Up

let activeChallengeId = null;
let pendingSignupUsername = '';

// Tab switcher (Sign In <-> Patient Sign Up)
function switchAuthTab(tab) {
    const loginForm = document.getElementById('form-login');
    const twofaForm = document.getElementById('form-2fa');
    const captchaForm = document.getElementById('form-captcha');
    const signupForm = document.getElementById('form-signup');
    const signupQrPanel = document.getElementById('signup-totp-setup');
    const tabLogin = document.getElementById('tab-btn-login');
    const tabSignup = document.getElementById('tab-btn-signup');
    const alertBox = document.getElementById('auth-alert');

    alertBox.className = 'alert hidden';
    alertBox.textContent = '';

    // Always hide multi-step panels when switching tabs
    twofaForm.classList.add('hidden');
    captchaForm.classList.add('hidden');
    if (signupQrPanel) signupQrPanel.classList.add('hidden');

    if (tab === 'login') {
        activeChallengeId = null;
        loginForm.classList.remove('hidden');
        signupForm.classList.add('hidden');
        tabLogin.classList.add('active');
        tabSignup.classList.remove('active');
    } else {
        activeChallengeId = null;
        loginForm.classList.add('hidden');
        signupForm.classList.remove('hidden');
        tabLogin.classList.remove('active');
        tabSignup.classList.add('active');
    }
}

// Reset back to Step 1 of Sign In
function resetLoginFlow() {
    activeChallengeId = null;
    document.getElementById('twofa-code').value = '';
    document.getElementById('captcha-input').value = '';
    document.getElementById('dev-otp-banner').classList.add('hidden');
    document.getElementById('form-2fa').classList.add('hidden');
    document.getElementById('form-captcha').classList.add('hidden');
    document.getElementById('form-login').classList.remove('hidden');
    document.getElementById('auth-alert').className = 'alert hidden';
}

// Display alert message
function showAlert(message, type = 'danger') {
    const alertBox = document.getElementById('auth-alert');
    if (!alertBox) return;
    alertBox.className = `alert alert-${type}`;
    alertBox.textContent = message;
    alertBox.classList.remove('hidden');
}

// Validate password strength on client side
function validateSignupPassword(password) {
    const specialCharRegex = /[!@#$%^&*(),.?":{}|<>\-_=+\[\]\\/;`~']/;
    if (!password || password.length < 8) {
        return 'Password must be at least 8 characters long and contain at least one special character.';
    }
    if (!specialCharRegex.test(password)) {
        return 'Password must be at least 8 characters long and contain at least one special character (e.g. !@#$%^&*).';
    }
    return null;
}

// Live password rules indicator on Sign-Up form
function updatePasswordRulesUI(password) {
    const lenEl = document.getElementById('pwd-rule-len');
    const specEl = document.getElementById('pwd-rule-special');
    if (!lenEl || !specEl) return;

    const hasLen = password && password.length >= 8;
    const hasSpec = /[!@#$%^&*(),.?":{}|<>\-_=+\[\]\\/;`~']/.test(password || '');

    lenEl.classList.toggle('valid', hasLen);
    lenEl.textContent = (hasLen ? '✓ ' : '○ ') + 'At least 8 characters';

    specEl.classList.toggle('valid', hasSpec);
    specEl.textContent = (hasSpec ? '✓ ' : '○ ') + 'Contains at least 1 special character (!@#$%^&*)';
}

// Toggle password visibility
function togglePasswordVisibility(inputId, btn) {
    const input = document.getElementById(inputId);
    if (!input) return;
    if (input.type === 'password') {
        input.type = 'text';
        btn.textContent = '🙈';
    } else {
        input.type = 'password';
        btn.textContent = '👁';
    }
}

// ==========================================
// 1. UNIFIED LOGIN (STEP 1: CREDENTIALS)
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
        } else if (data.status === '2fa_required') {
            activeChallengeId = data.challenge_id;
            document.getElementById('form-login').classList.add('hidden');
            document.getElementById('form-2fa').classList.remove('hidden');
            renderTwoFAStep(data);
            showAlert(data.message || 'Verification required.', 'success');
            document.getElementById('twofa-code').focus();
        } else {
            redirectAuthenticatedUser(data);
        }
    } catch (err) {
        showAlert('Network error connecting to pathology authentication server.');
    } finally {
        btn.disabled = false;
        btn.textContent = 'Sign In';
    }
}

function renderTwoFAStep(data) {
    document.getElementById('twofa-code').value = '';
    const badge = document.getElementById('twofa-step-badge');
    const subtitle = document.getElementById('twofa-subtitle');
    const resendBtn = document.getElementById('btn-resend-2fa');
    const switchEmailBtn = document.getElementById('btn-switch-email');
    const switchTotpBtn = document.getElementById('btn-switch-totp');

    if (data.auth_method === 'authenticator') {
        badge.textContent = 'Step 1 of 2 • Authenticator App';
        subtitle.textContent = 'Open Google Authenticator, Microsoft Authenticator, or Authy and enter the 6-digit code.';
        resendBtn.classList.add('hidden');
        switchTotpBtn.classList.add('hidden');
        if (data.masked_email) {
            switchEmailBtn.classList.remove('hidden');
        } else {
            switchEmailBtn.classList.add('hidden');
        }
        document.getElementById('dev-otp-banner').classList.add('hidden');
    } else {
        badge.textContent = 'Step 1 of 2 • Email 2FA';
        subtitle.textContent = `Enter the 6-digit verification code sent to ${data.masked_email || 'your email'}.`;
        resendBtn.classList.remove('hidden');
        switchEmailBtn.classList.add('hidden');
        if (data.totp_enabled) {
            switchTotpBtn.classList.remove('hidden');
        } else {
            switchTotpBtn.classList.add('hidden');
        }
        updateDevOtpBanner(data);
    }
}

async function handleSwitch2FAMethod(method) {
    if (!activeChallengeId) return;
    try {
        const res = await signedFetch('/api/auth/switch-2fa-method', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ challenge_id: activeChallengeId, method })
        });
        const data = await res.json();
        if (!res.ok) {
            showAlert(data.detail || 'Could not switch 2FA method.');
        } else {
            renderTwoFAStep(data);
            showAlert(data.message, 'success');
            document.getElementById('twofa-code').focus();
        }
    } catch (err) {
        showAlert('Network error switching 2FA method.');
    }
}

function updateDevOtpBanner(data) {
    const devBanner = document.getElementById('dev-otp-banner');
    if (data.dev_otp) {
        devBanner.innerHTML =
            `<strong>Local Dev Mode (SMTP not configured):</strong> Your 6-digit code is <code>${data.dev_otp}</code>`;
        devBanner.classList.remove('hidden');
    } else {
        devBanner.classList.add('hidden');
        devBanner.innerHTML = '';
    }
}

// ==========================================
// 2. PATIENT 2FA VERIFICATION (STEP 2)
// ==========================================
async function handleVerify2FA(e) {
    e.preventDefault();
    const otpCode = document.getElementById('twofa-code').value.trim();
    const btn = document.getElementById('btn-verify-2fa');

    if (!activeChallengeId) {
        showAlert('Login session missing. Please sign in again.');
        resetLoginFlow();
        return;
    }

    if (!/^\d{6}$/.test(otpCode)) {
        showAlert('Please enter a valid 6-digit numeric code.');
        return;
    }

    btn.disabled = true;
    btn.textContent = 'Verifying Code...';

    try {
        const res = await signedFetch('/api/auth/verify-2fa', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                challenge_id: activeChallengeId,
                otp_code: otpCode
            })
        });

        const data = await res.json();

        if (!res.ok) {
            showAlert(data.detail || 'Invalid 6-digit verification code.');
        } else if (data.status === 'captcha_required') {
            // 2FA verified -> show Step 3 (CAPTCHA)
            document.getElementById('form-2fa').classList.add('hidden');
            document.getElementById('dev-otp-banner').classList.add('hidden');
            document.getElementById('form-captcha').classList.remove('hidden');
            document.getElementById('captcha-img').src = data.captcha_image;
            document.getElementById('captcha-input').value = '';
            showAlert(data.message || '2FA verified! Complete the CAPTCHA below.', 'success');
            document.getElementById('captcha-input').focus();
        }
    } catch (err) {
        showAlert('Network error verifying 2FA code.');
    } finally {
        btn.disabled = false;
        btn.textContent = 'Verify 6-Digit Code';
    }
}

async function handleResend2FA() {
    if (!activeChallengeId) return;
    const btn = document.getElementById('btn-resend-2fa');
    btn.disabled = true;
    btn.textContent = 'Sending...';

    try {
        const res = await signedFetch('/api/auth/resend-2fa', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ challenge_id: activeChallengeId })
        });
        const data = await res.json();

        if (!res.ok) {
            showAlert(data.detail || 'Could not resend verification code.');
        } else {
            updateDevOtpBanner(data);
            showAlert(data.message || 'A new 6-digit verification code has been sent.', 'success');
        }
    } catch (err) {
        showAlert('Network error resending verification code.');
    } finally {
        btn.disabled = false;
        btn.textContent = '↻ Resend Code';
    }
}

// ==========================================
// 3. PATIENT CAPTCHA VERIFICATION (STEP 3)
// ==========================================
async function handleRefreshCaptcha() {
    if (!activeChallengeId) return;
    const btn = document.getElementById('btn-refresh-captcha');
    btn.disabled = true;

    try {
        const res = await signedFetch('/api/auth/refresh-captcha', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ challenge_id: activeChallengeId })
        });
        const data = await res.json();
        if (res.ok && data.captcha_image) {
            document.getElementById('captcha-img').src = data.captcha_image;
            document.getElementById('captcha-input').value = '';
            document.getElementById('captcha-input').focus();
        } else {
            showAlert(data.detail || 'Could not refresh CAPTCHA.');
        }
    } catch (err) {
        showAlert('Network error refreshing CAPTCHA.');
    } finally {
        btn.disabled = false;
    }
}

async function handleVerifyCaptcha(e) {
    e.preventDefault();
    const captchaInput = document.getElementById('captcha-input').value.trim();
    const btn = document.getElementById('btn-verify-captcha');

    if (!activeChallengeId) {
        showAlert('Login session expired. Please sign in again.');
        resetLoginFlow();
        return;
    }

    if (!captchaInput) {
        showAlert('Please enter the characters shown in the CAPTCHA image.');
        return;
    }

    btn.disabled = true;
    btn.textContent = 'Verifying CAPTCHA...';

    try {
        const res = await signedFetch('/api/auth/verify-captcha', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                challenge_id: activeChallengeId,
                captcha_input: captchaInput
            })
        });

        const data = await res.json();

        if (!res.ok) {
            if (data.captcha_image) {
                document.getElementById('captcha-img').src = data.captcha_image;
                document.getElementById('captcha-input').value = '';
                document.getElementById('captcha-input').focus();
            }
            showAlert(data.detail || 'Incorrect CAPTCHA. Please try again.');
        } else {
            activeChallengeId = null;
            redirectAuthenticatedUser(data);
        }
    } catch (err) {
        showAlert('Network error verifying CAPTCHA.');
    } finally {
        btn.disabled = false;
        btn.textContent = 'Verify CAPTCHA & Complete Login';
    }
}

// Shared redirect after full authentication
function redirectAuthenticatedUser(data) {
    if (data.role === 'doctor') {
        showAlert(`Welcome Dr. ${data.user.name}! Redirecting to Doctor Portal...`, 'success');
        sessionStorage.setItem('doctor_id', data.user.id);
        sessionStorage.setItem('doctor_name', data.user.name);
        setTimeout(() => {
            window.location.href = `/doctor-dashboard?id=${data.user.id}&name=${encodeURIComponent(data.user.name)}`;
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
        showAlert(`Welcome ${data.user.name}! Verification complete. Redirecting to Patient Portal...`, 'success');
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

// ==========================================
// 4. PATIENT SIGN-UP (PATIENTS ONLY)
// ==========================================
async function handlePatientSignUp(e) {
    e.preventDefault();
    const name = document.getElementById('signup-name').value.trim();
    const email = document.getElementById('signup-email').value.trim();
    const cnic = document.getElementById('signup-cnic').value.trim();
    const contact = document.getElementById('signup-contact').value.trim();
    const history = document.getElementById('signup-history').value.trim();
    const username = document.getElementById('signup-username').value.trim();
    const password = document.getElementById('signup-password').value;
    const twofaMethod = document.getElementById('signup-2fa-method').value;
    const btn = document.getElementById('btn-signup');

    // Enforce password rule on client side before API call
    const passwordError = validateSignupPassword(password);
    if (passwordError) {
        showAlert(passwordError, 'danger');
        document.getElementById('signup-password').focus();
        return;
    }

    btn.disabled = true;
    btn.textContent = 'Creating Account...';

    try {
        const res = await signedFetch('/api/auth/signup', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                name,
                email,
                cnic,
                contact,
                medical_history: history,
                username,
                password,
                twofa_method: twofaMethod
            })
        });

        const data = await res.json();

        if (!res.ok) {
            const detailMsg = Array.isArray(data.detail)
                ? data.detail.map(item => item.msg).join(' ')
                : (data.detail || 'Sign up failed. Please check your inputs.');
            showAlert(detailMsg, 'danger');
        } else if (data.totp_qr && data.totp_secret) {
            // Show Authenticator QR setup panel right after account creation
            pendingSignupUsername = username;
            document.getElementById('form-signup').reset();
            updatePasswordRulesUI('');
            document.getElementById('form-signup').classList.add('hidden');
            document.getElementById('signup-totp-qr').src = data.totp_qr;
            document.getElementById('signup-totp-secret').textContent = data.totp_secret;
            document.getElementById('signup-totp-setup').classList.remove('hidden');
            showAlert(data.message, 'success');
        } else {
            document.getElementById('form-signup').reset();
            updatePasswordRulesUI('');
            switchAuthTab('login');
            document.getElementById('login-username').value = username;
            document.getElementById('login-password').value = '';
            showAlert(
                data.message || 'Account created! Please sign in to verify your email (2FA) and CAPTCHA.',
                'success'
            );
            document.getElementById('login-password').focus();
        }
    } catch (err) {
        showAlert('Network error while creating patient account.');
    } finally {
        btn.disabled = false;
        btn.textContent = 'Create Patient Account';
    }
}

function finishSignupTotpSetup() {
    const uname = pendingSignupUsername;
    pendingSignupUsername = '';
    switchAuthTab('login');
    if (uname) {
        document.getElementById('login-username').value = uname;
    }
    showAlert('Authenticator linked! Enter your username and password to sign in.', 'success');
    document.getElementById('login-password').focus();
}
