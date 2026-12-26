/* Where the Breakpoint server is.
   apiBase: null  -> static site: incidents and grading in the browser (the original app).
   apiBase: ""    -> served by the Breakpoint server itself (the server replaces this file).
   apiBase: "https://your-api.onrender.com" -> a static host (e.g. Vercel) talking to a separate server. */
window.BP_CONFIG = window.BP_CONFIG || { apiBase: null };
