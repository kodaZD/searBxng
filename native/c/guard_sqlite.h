#ifndef SBXNG_GUARD_SQLITE_H
#define SBXNG_GUARD_SQLITE_H

#include <stddef.h>
#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

typedef struct sbxng_guard sbxng_guard_t;

typedef enum sbxng_reserve_status {
    SBXNG_RESERVE_OK = 0,       /* Slot reserved; sleep wait_ms if > 0 before sending. */
    SBXNG_RESERVE_COOLDOWN = 1, /* Engine is in active cooldown; retry_after_ms left. */
    SBXNG_RESERVE_BUSY = 2,     /* Wait would exceed max_wait_ms or window full. */
    SBXNG_RESERVE_ERROR = -1,
} sbxng_reserve_status_t;

typedef struct sbxng_reserve_result {
    sbxng_reserve_status_t status;
    uint32_t wait_ms;
    uint32_t retry_after_ms;
    uint32_t identity;         /* 0 = Chrome, 1 = Firefox, 2 = Safari */
    uint32_t busy_count;       /* Recent hits in busy window (e.g. 5 min) */
} sbxng_reserve_result_t;

/* Opens or creates SQLite WAL guard DB at db_path. Returns NULL on error. */
sbxng_guard_t *sbxng_guard_open(const char *db_path);
void sbxng_guard_close(sbxng_guard_t *g);

/* Atomically reserves a slot via BEGIN IMMEDIATE with spacing + jitter + window quota.
 * min_spacing_ms: base pause between requests (0..30% jitter added).
 * window_secs / window_max: sliding window cap (0 disables).
 * busy_window_secs: window for busy_count reporting (e.g. 300).
 * max_wait_ms: maximum acceptable wait before returning SBXNG_RESERVE_BUSY. */
sbxng_reserve_result_t sbxng_guard_reserve(
    sbxng_guard_t *g,
    const char *engine,
    uint32_t min_spacing_ms,
    uint32_t window_secs,
    uint32_t window_max,
    uint32_t busy_window_secs,
    uint32_t max_wait_ms);

/* Checks cooldown / busy count without reserving a slot. */
sbxng_reserve_result_t sbxng_guard_peek(
    sbxng_guard_t *g,
    const char *engine,
    uint32_t busy_window_secs);

/* Records a successful response (resets consecutive refusal streak & saves identity). */
void sbxng_guard_record_ok(sbxng_guard_t *g, const char *engine, uint32_t identity);

/* Records a refusal (kind: 1 = rate_limited, 2 = blocked).
 * retry_after_secs: parsed Retry-After header or 0 if absent.
 * Applies short exponential backoff and returns applied cooldown in seconds. */
uint32_t sbxng_guard_record_refusal(
    sbxng_guard_t *g,
    const char *engine,
    int kind,
    uint32_t retry_after_secs);

/* Advances identity (0->1->2->0) only if current DB identity == refused_identity.
 * Returns the next identity to try. */
uint32_t sbxng_guard_rotate_identity(
    sbxng_guard_t *g,
    const char *engine,
    uint32_t refused_identity);

/* Session cookies / tokens (TTL in seconds, wiped on refusal). */
int sbxng_guard_get_session(sbxng_guard_t *g, const char *engine, const char *kind,
                           char *out_buf, size_t out_cap, size_t *out_len);
void sbxng_guard_set_session(sbxng_guard_t *g, const char *engine, const char *kind,
                            const char *value, size_t value_len, uint32_t ttl_secs);
void sbxng_guard_forget_session(sbxng_guard_t *g, const char *engine);

/* Query result cache (10-min default TTL). Returns 1 on hit, 0 on miss.
 * Caller frees *out_payload via sbxng_guard_free(). */
int sbxng_guard_cache_get(sbxng_guard_t *g, const char *key,
                         uint8_t **out_payload, size_t *out_len);
void sbxng_guard_cache_put(sbxng_guard_t *g, const char *key,
                          const uint8_t *payload, size_t payload_len,
                          uint32_t ttl_secs);

/* Relay destination cache (24h default TTL), keyed by "host|title". Returns 1 on hit. */
int sbxng_guard_relay_get(sbxng_guard_t *g, const char *key,
                         char *out_url, size_t out_cap, size_t *out_len);
void sbxng_guard_relay_put(sbxng_guard_t *g, const char *key,
                          const char *url, size_t url_len, uint32_t ttl_secs);

/* Records observed engine latency in ms (EWMA persisted for smart routing). */
void sbxng_guard_record_latency(sbxng_guard_t *g, const char *engine, uint32_t elapsed_ms);
uint32_t sbxng_guard_get_latency(sbxng_guard_t *g, const char *engine);

void sbxng_guard_free(void *ptr);

#ifdef __cplusplus
}
#endif

#endif /* SBXNG_GUARD_SQLITE_H */
