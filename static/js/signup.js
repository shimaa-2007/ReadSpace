const signupForm = document.getElementById('signup-form');
const signupMessage = document.getElementById('form-message');

// Create default admin account if it doesn't exist
async function createDefaultAdmin() {
    const users = getAll('users');
    const adminExists = users.some(function (user) {
        return user.username === 'admin';
    });

    if (!adminExists) {
        const passwordHash = await hashPassword('Admin123');
        insert('users', {
            username: 'admin',
            email: 'admin@library.com',
            password: passwordHash,
            role: 'admin'
        });
    }
}
createDefaultAdmin();

initSignupValidation(signupForm);

signupForm.addEventListener('submit', async function (event) {
    event.preventDefault();

    clearMessage(signupMessage);
    if (!validateForm(signupForm)) {
        return;
    }

    const values = getFormValues(signupForm);
    const passwordHash = await hashPassword(values.password);

    const role = document.getElementById('role').value;

    // Save new user
    insert('users', {
        username: values.username,
        email: values.email,
        password: passwordHash,
        role: role
    });

    location.href = '3-login.html?registered=1';
});