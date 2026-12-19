/*
 * "Show password" checkbox for the sign-up and login forms.
 * Pure interface behavior: it only switches the input type of the password
 * fields in the same form as the checkbox.
 */
(function () {
  function init() {
    const checkbox = document.getElementById('show-password');
    if (!checkbox || !checkbox.form) return;

    const form = checkbox.form;
    const fields = Array.prototype.slice.call(
      form.querySelectorAll('input[type="password"]')
    );
    if (fields.length === 0) return;

    function setVisible(visible) {
      fields.forEach(function (field) {
        field.type = visible ? 'text' : 'password';
      });
    }

    checkbox.addEventListener('change', function () {
      setVisible(checkbox.checked);
    });

    // Hide the passwords again when the form is sent, so the browser does not
    // treat them as plain text fields (autocomplete, trimming rules).
    form.addEventListener('submit', function () {
      checkbox.checked = false;
      setVisible(false);
    });
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', init);
  } else {
    init();
  }
})();
