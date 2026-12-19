/*
 * Shared client-side validation helpers (Phase 2 rules, kept in Phase 3).
 *
 * - HTML5 attributes rendered by Django cover required/type/length/pattern.
 * - JavaScript covers only what attributes cannot: comparing two fields and
 *   checks that need stored data (asked from the server with fetch()).
 * - Every JS rule reports through setCustomValidity and runs on the input,
 *   change and submit events, so CSS :valid / :invalid styling applies.
 * - Nothing is read from or written to localStorage/sessionStorage, and the
 *   server's answer on submit is always final.
 */

const validationRules = new WeakMap();

function addRule(field, ruleFn) {
  if (!field) return;
  if (!validationRules.has(field)) validationRules.set(field, []);
  validationRules.get(field).push(ruleFn);
}

function isTrimmedTextField(field) {
  return field.tagName === 'TEXTAREA' ||
    (field.tagName === 'INPUT' && (field.type === 'text' || field.type === 'email'));
}

function blankTextMessage(field) {
  if (isTrimmedTextField(field) && field.required &&
      field.value !== '' && field.value.trim() === '') {
    return 'This field cannot be empty or contain only spaces.';
  }
  return '';
}

function checkField(field) {
  if (!field || !field.setCustomValidity) return true;
  let message = blankTextMessage(field);
  if (message === '') {
    const rules = validationRules.get(field) || [];
    for (const rule of rules) {
      message = rule(field);
      if (message !== '') break;
    }
  }
  field.setCustomValidity(message);
  return message === '';
}

function initValidation(form) {
  if (!form) return;
  const recheck = function (event) {
    if (event.target.setCustomValidity) checkField(event.target);
  };
  form.addEventListener('input', recheck);
  form.addEventListener('change', recheck);
}

function validateForm(form) {
  form.querySelectorAll('input, textarea, select').forEach(checkField);
  if (!form.checkValidity()) {
    form.reportValidity();
    return false;
  }
  return true;
}

function addPasswordMatchRule(passwordField, confirmField) {
  if (!passwordField || !confirmField) return;
  addRule(confirmField, function (field) {
    if (field.value === '') return '';
    return field.value !== passwordField.value ? 'Passwords do not match.' : '';
  });
  passwordField.addEventListener('input', function () { checkField(confirmField); });
  passwordField.addEventListener('change', function () { checkField(confirmField); });
}

/* ---------- Server-backed availability checks (username / email) ---------- */

// field -> { value, taken, pending (Promise|null), controller, timer }
const availabilityState = new WeakMap();
const availabilityFields = [];

// True when the field passes its own HTML5 rules (ignoring our custom error),
// so the server is only asked about values that could actually be saved.
function passesNativeRules(field) {
  const previous = field.validationMessage;
  const hadCustom = field.validity.customError;
  field.setCustomValidity('');
  const ok = field.validity.valid;
  if (hadCustom) field.setCustomValidity(previous);
  return ok;
}

function sameValue(a, b) {
  return String(a).trim().toLowerCase() === String(b).trim().toLowerCase();
}

function lookupAvailability(field, url, paramName) {
  const state = availabilityState.get(field);
  const value = field.value.trim();

  if (state.controller) state.controller.abort();
  state.controller = null;

  if (value === '' || !passesNativeRules(field)) {
    state.value = value;
    state.taken = false;
    state.pending = null;
    checkField(field);
    return Promise.resolve();
  }
  if (state.pending === null && state.value !== null && sameValue(state.value, value)) {
    checkField(field);
    return Promise.resolve();
  }

  const controller = new AbortController();
  const query = new URLSearchParams();
  query.set(paramName, value);
  state.controller = controller;
  state.value = value;
  state.taken = false;

  const request = fetch(url + '?' + query.toString(), {
    method: 'GET',
    headers: { 'Accept': 'application/json' },
    credentials: 'same-origin',
    signal: controller.signal
  })
    .then(function (response) {
      if (!response.ok) throw new Error('Availability check failed');
      return response.json();
    })
    .then(function (data) {
      // state.value is still `value` here: a newer lookup would have aborted
      // this request first.
      state.taken = data.taken === true;
    })
    .catch(function (error) {
      if (error.name === 'AbortError') return;
      // Network/server problem: do not block the user; the server re-checks
      // uniqueness when the form is submitted.
      state.taken = false;
    })
    .finally(function () {
      if (state.controller === controller) {
        state.controller = null;
        state.pending = null;
        checkField(field);
      }
    });

  state.pending = request;
  return request;
}

function addAvailabilityRule(field, url, paramName, message) {
  if (!field || !url) return;

  availabilityState.set(field, {
    value: null, taken: false, pending: null, controller: null, timer: null
  });
  availabilityFields.push(field);

  addRule(field, function (f) {
    const state = availabilityState.get(f);
    if (!state.taken || state.value === null) return '';
    return sameValue(state.value, f.value) ? message : '';
  });

  field.addEventListener('input', function () {
    const state = availabilityState.get(field);
    clearTimeout(state.timer);
    state.timer = setTimeout(function () {
      lookupAvailability(field, url, paramName);
    }, 300);
  });
  field.addEventListener('change', function () {
    const state = availabilityState.get(field);
    clearTimeout(state.timer);
    lookupAvailability(field, url, paramName);
  });

  field.dataset.availabilityUrl = url;
  field.dataset.availabilityParam = paramName;

  // Re-check a value the server sent back after an error.
  if (field.value.trim() !== '') lookupAvailability(field, url, paramName);
}

function pendingAvailabilityChecks(form) {
  const pending = [];
  availabilityFields.forEach(function (field) {
    if (!form.contains(field)) return;
    const state = availabilityState.get(field);
    if (state.timer) clearTimeout(state.timer);
    if (state.value === null || !sameValue(state.value, field.value) || state.pending) {
      pending.push(state.pending ||
        lookupAvailability(field, field.dataset.availabilityUrl, field.dataset.availabilityParam));
    }
  });
  return pending;
}

/*
 * Submit-time check: re-run every rule, and wait for any availability
 * request still in flight before letting the form go to the server.
 */
function initSubmitValidation(form) {
  if (!form) return;
  form.addEventListener('submit', function (event) {
    if (!validateForm(form)) {
      event.preventDefault();
      return;
    }
    const pending = pendingAvailabilityChecks(form);
    if (pending.length === 0) return;

    event.preventDefault();
    Promise.all(pending).then(function () {
      if (pendingAvailabilityChecks(form).length === 0 && validateForm(form)) {
        form.requestSubmit();
      }
    });
  });
}

/* ---------------------------- Generic helpers ---------------------------- */

function getFormValues(form) {
  const values = {};
  form.querySelectorAll('input, textarea, select').forEach(function (field) {
    if (!field.name || field.disabled) return;
    if (field.type === 'checkbox') return;
    if (field.type === 'radio' && !field.checked) return;
    values[field.name] = field.type === 'password' ? field.value : field.value.trim();
  });
  return values;
}

function showMessage(element, text, type) {
  element.textContent = text;
  element.classList.remove('success', 'error');
  element.classList.add('message', type);
  element.hidden = false;
}

function clearMessage(element) {
  element.textContent = '';
  element.classList.remove('success', 'error');
  element.hidden = true;
}

function normalizeText(value) {
  return String(value ?? '').trim().toLowerCase();
}

function matchesSearch(text, query) {
  return normalizeText(text).includes(normalizeText(query));
}
