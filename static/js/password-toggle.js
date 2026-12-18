    document.addEventListener('DOMContentLoaded', function () {
    const checkbox = document.getElementById('show-password');
    if (!checkbox) return;

    const fields = document.querySelectorAll('input[name="password"], input[name="confirmPassword"]');

    checkbox.addEventListener('change', function () {
        fields.forEach(function (field) {
        field.type = checkbox.checked ? 'text' : 'password';
        });
    });

    // validation.js trims non-password fields, so switch back before submit
    document.addEventListener('submit', function () {
        checkbox.checked = false;
        fields.forEach(function (field) { field.type = 'password'; });
    }, true);
    });