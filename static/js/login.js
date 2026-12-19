/*
 * Login page (templates/accounts/login.html).
 *
 * Both fields are required through HTML5 attributes rendered by Django.
 * Credentials are checked only by Django's AuthenticationForm on the server;
 * this file never looks up users, compares passwords or stores a session.
 */
(function () {
  const form = document.getElementById('login-form');
  if (!form) return;

  initValidation(form);
  initSubmitValidation(form);
})();
