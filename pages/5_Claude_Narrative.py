import time
import streamlit as st
from src.ui_components import page_heading
from src.ui_access import private_upload_allowed
from src.ui_analysis import active_analysis, show_metrics
from src.claude import ClaudeConfig, ClaudeError, build_payload, deterministic_summary, generate_narrative, review_warnings
page_heading("Claude narrative", "Free rule-based summary and optional Claude integration.")
view, metrics, period, signature = active_analysis()
show_metrics(metrics, period)
payload = build_payload(view, metrics)
st.subheader("Deterministic summary (no AI)")
st.write(deterministic_summary(payload))
with st.expander("Preview the exact aggregate-only API payload"):
    st.json(payload)
st.subheader("Optional Claude-generated narrative")
if private_upload_allowed() or st.session_state.get("ws_principal"):
    st.info("External AI is disabled in trial workspaces to prevent sending financial aggregates to third parties. The free deterministic summary remains available.")
    st.stop()
config = ClaudeConfig.from_env()
if not config.ready:
    st.info("Claude is disabled or not configured on this server. All non-AI functionality, including PDF reporting, remains available.")
    st.caption("For authorized private deployments, set WORKSMART_ENABLE_CLAUDE, ANTHROPIC_API_KEY and ANTHROPIC_MODEL as secure server secrets. Do not expose a shared API key in a public demo.")
    st.stop()
if view.empty:
    st.info("Select eligible transactions before requesting a narrative.")
    st.stop()
consent = st.checkbox("I authorize sending only the aggregate payload above to Anthropic. The request may incur API usage charges.")
if st.button("Generate Claude narrative", disabled=not consent, type="primary"):
    if time.monotonic() - st.session_state.get("last_ai_call", -10000) < 15:
        st.warning("Wait at least 15 seconds between requests.")
    else:
        st.session_state.last_ai_call=time.monotonic()
        st.session_state.pop("ai_result",None)
        st.session_state.pop("ai_review",None)
        try:
            with st.spinner("Requesting Claude narrative…"):
                text=generate_narrative(payload, config, consent=consent)
            st.session_state.ai_result={"signature":signature,"text":text}
        except ClaudeError as exc:
            st.error(str(exc))
result=st.session_state.get("ai_result")
if result and result["signature"]==signature:
    st.caption("AI-generated text. Not independently verified.")
    st.text(result["text"])
    for warning in review_warnings(result["text"],payload): st.warning(warning)
    with st.form("review-narrative-"+signature[:12]):
        edited=st.text_area("Review and correct the narrative",value=result["text"],max_chars=2500)
        approved=st.checkbox("I checked the text against the supplied aggregates and removed unsupported claims.")
        submit=st.form_submit_button("Approve narrative for PDF")
    if submit:
        if not approved or not edited.strip():
            st.error("Review the text and confirm before approving.")
        elif review_warnings(edited,payload):
            st.error("Resolve the automated review flags before approving.")
        else:
            st.session_state.ai_review={"signature":signature,"text":edited.strip()}
            st.success("Reviewed narrative is ready for PDF export.")
    if st.session_state.get("ai_review",{}).get("signature")==signature:
        st.success("Approved narrative available for the active analysis.")
elif result:
    st.info("The analysis changed. Generate a new narrative for the current filters.")
