/**
 * Client-Side HMAC-SHA256 Request Signing Helper (Web Crypto API)
 *
 * NOTE (Lab Demo): This uses a static shared secret matching `HMAC_SECRET` in `Proj/.env`.
 * In a production application, never embed a static HMAC secret in client-side JS;
 * instead, issue short-lived per-session derived keys after user authentication.
 */

const HMAC_SECRET = "3109493bad307b03dec764213a531065dd67880a6bd2139f20b194b8a1eceda8";
const _textEncoder = new TextEncoder();
let _cryptoKeyPromise = null;

function _getHmacKey() {
    if (!_cryptoKeyPromise) {
        _cryptoKeyPromise = crypto.subtle.importKey(
            "raw",
            _textEncoder.encode(HMAC_SECRET),
            { name: "HMAC", hash: { name: "SHA-256" } },
            false,
            ["sign"]
        );
    }
    return _cryptoKeyPromise;
}

function _bufferToHex(buffer) {
    return Array.from(new Uint8Array(buffer))
        .map((b) => b.toString(16).padStart(2, "0"))
        .join("");
}

/**
 * Drop-in replacement for fetch() that signs requests with X-Timestamp and X-Signature.
 * Canonical message format: `${timestamp}.${bodyString}`
 */
async function signedFetch(url, options = {}) {
    const timestamp = Math.floor(Date.now() / 1000).toString();
    const hasBody = options.body !== undefined && options.body !== null;
    const bodyString = hasBody
        ? (typeof options.body === "string" ? options.body : JSON.stringify(options.body))
        : "";

    const message = `${timestamp}.${bodyString}`;
    const key = await _getHmacKey();
    const signatureBuffer = await crypto.subtle.sign("HMAC", key, _textEncoder.encode(message));
    const signatureHex = _bufferToHex(signatureBuffer);

    const headers = new Headers(options.headers || {});
    headers.set("X-Timestamp", timestamp);
    headers.set("X-Signature", signatureHex);

    const fetchOptions = {
        ...options,
        headers,
    };

    if (hasBody) {
        fetchOptions.body = bodyString;
    }

    return fetch(url, fetchOptions);
}

window.signedFetch = signedFetch;
