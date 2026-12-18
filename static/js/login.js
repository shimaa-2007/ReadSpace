const loginForm = document.getElementById('login-form');
const loginMessage = document.getElementById('form-message');

initValidation(loginForm);

// Show success message after signup
const pageParams = new URLSearchParams(location.search);
if (pageParams.get('registered') === '1') {
    showMessage(
        loginMessage,
        'Account created successfully. Please log in.','success'
    );
}

loginForm.addEventListener('submit', async function (event) {
    event.preventDefault();
    clearMessage(loginMessage);

    if (!validateForm(loginForm)) {
        return;
    }

    const values = getFormValues(loginForm);
    const enteredUsername = values.username.toLowerCase();

    const users = find('users', function (user) {
        return String(user.username).trim().toLowerCase() === enteredUsername;
    });

    const user = users.length > 0 ? users[0] : null;
    const enteredPasswordHash = await hashPassword(values.password);

    // Check username and password
    if (!user || user.password !== enteredPasswordHash) {
        showMessage(
            loginMessage,
            'Invalid username or password',
            'error'
        );
        return;
    }

    setSession(user);
    location.href = getHomePage(user.role);
});
