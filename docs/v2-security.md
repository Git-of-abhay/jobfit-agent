# JobFit Agent v2 security notes

HTTP request bodies are capped by `JOBFIT_MAX_REQUEST_BYTES`. JSON responses are
marked `no-store`, MIME sniffing is disabled, and the browser policy limits
scripts and styles to the local application. This is defense in depth; the
local database and optional external providers still require operator review.
