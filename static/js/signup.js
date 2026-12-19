/*
 * Sign-up page (templates/accounts/signup.html).
 *
 * Client-side checks only: the Django SignUpForm re-checks every rule on the
 * server, and its answer is final. The form submits normally to Django; this
 * file never creates accounts, hashes passwords or stores any data.
 */
(function () {
  const form = document.getElementById('signup-form');
  if (!form) return;

  initValidation(form);

  // Uniqueness needs stored data, so ask the server ({"taken": true|false}).
  addAvailabilityRule(
    form.elements.username,
    form.dataset.usernameCheckUrl,
    'username',
    'This username is already taken.'
  );
  addAvailabilityRule(
    form.elements.email,
    form.dataset.emailCheckUrl,
    'email',
    'This email is already registered.'
  );

  // Comparing two fields is something HTML5 attributes cannot express.
  addPasswordMatchRule(form.elements.password1, form.elements.password2);

  initSubmitValidation(form);
})();
