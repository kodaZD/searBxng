#ifndef SBXNG_HTTP_MULTI_H
#define SBXNG_HTTP_MULTI_H

#include <stddef.h>
#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

typedef struct sbxng_http_pool sbxng_http_pool_t;

typedef enum sbxng_http_identity {
    SBXNG_ID_API = 0,     /* Honest identifiable User-Agent for public APIs */
    SBXNG_ID_CHROME = 1,  /* Chrome browser header + TLS profile */
    SBXNG_ID_FIREFOX = 2, /* Firefox browser header + TLS profile */
    SBXNG_ID_SAFARI = 3,  /* Safari browser header + TLS profile */
} sbxng_http_identity_t;

typedef enum sbxng_http_err {
    SBXNG_HTTP_OK = 0,
    SBXNG_HTTP_TIMEOUT = 1,
    SBXNG_HTTP_CANCELLED = 2,
    SBXNG_HTTP_TOO_LARGE = 3,
    SBXNG_HTTP_NETWORK = 4,
    SBXNG_HTTP_SSRF_BLOCKED = 5,
    SBXNG_HTTP_INVALID_REQ = 6,
} sbxng_http_err_t;

typedef struct sbxng_http_req {
    uint32_t tag;                  /* Caller-assigned request identifier */
    const char *url;
    const char *method;            /* NULL or "GET", or "POST" / "HEAD" */
    const char *post_body;         /* Optional POST payload */
    size_t post_body_len;
    const char *referer;           /* Optional Referer (also sets Sec-Fetch-Site) */
    const char *accept_language;   /* Optional Accept-Language */
    const char *cookie;            /* Optional Cookie header */
    const char *extra_headers;     /* Optional '\n'-separated "Name: Value" lines */
    const char *proxy_url;         /* Optional proxy URL */
    sbxng_http_identity_t identity;
    uint32_t timeout_ms;           /* Per-request timeout */
    uint32_t max_body_bytes;       /* 0 => default 2 MiB */
    uint8_t follow_redirects;      /* 1 = follow (SSRF-checked), 0 = capture Location */
    uint8_t use_http2;             /* 1 = allow HTTP/2, 0 = HTTP/1.1 */
} sbxng_http_req_t;

typedef struct sbxng_http_resp {
    uint32_t tag;
    sbxng_http_err_t err;
    int32_t status_code;           /* HTTP status code (0 on transport error) */
    uint32_t elapsed_ms;
    uint32_t retry_after_secs;     /* Parsed Retry-After if present, else 0 */
    uint8_t *body;                 /* Owned by caller until sbxng_http_resp_free */
    size_t body_len;
    char *effective_url;           /* Final URL or Location header when !follow */
    char *location;                /* Raw Location header if any */
    char *set_cookies;             /* '\n'-separated raw Set-Cookie values if any */
    char *error_detail;            /* Short error description on err != OK */
} sbxng_http_resp_t;

/* Callback invoked on the curl_multi event-loop thread as each request finishes.
 * Return value:
 *   -1 => keep waiting until normal deadlines
 *    0 => cancel all remaining in-flight requests IMMEDIATELY
 *   >0 => arm/tighten early-stop deadline to `now + return_ms` (if earlier than current) */
typedef int32_t (*sbxng_http_on_done_fn)(const sbxng_http_resp_t *resp, void *user_ctx);

/* Creates a reusable connection pool (call once per process / server). */
sbxng_http_pool_t *sbxng_http_pool_new(uint32_t max_idle_handles);
void sbxng_http_pool_free(sbxng_http_pool_t *pool);

/* Executes `count` requests concurrently on a single curl_multi event loop.
 * `out_resps` must have length `count`; each slot receives its response in index order.
 * If `on_done` is non-NULL, it is called as each transfer completes and can arm
 * sub-millisecond early-stop cancellation of slower transfers. */
int sbxng_http_exec_batch(
    sbxng_http_pool_t *pool,
    const sbxng_http_req_t *reqs,
    size_t count,
    uint32_t batch_deadline_ms,
    sbxng_http_on_done_fn on_done,
    void *user_ctx,
    sbxng_http_resp_t *out_resps);

/* Convenience single-request call reusing the warm connection pool. */
int sbxng_http_exec_one(
    sbxng_http_pool_t *pool,
    const sbxng_http_req_t *req,
    sbxng_http_resp_t *out_resp);

/* Frees heap buffers inside a response struct (zeroes set_cookies before free). */
void sbxng_http_resp_free(sbxng_http_resp_t *resp);

#ifdef __cplusplus
}
#endif

#endif /* SBXNG_HTTP_MULTI_H */
