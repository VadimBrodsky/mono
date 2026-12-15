# LD_DISABLE_LOGIN_FORM hides the form; removing ModelBackend disables passwords.
AUTHENTICATION_BACKENDS = ["mozilla_django_oidc.auth.OIDCAuthenticationBackend"]
