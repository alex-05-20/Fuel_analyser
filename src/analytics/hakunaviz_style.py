"""Scoped presentation for the Hakunaviz workspace."""
STYLE = """<style>
.st-key-hakunaviz_workspace {
 max-width:1120px; margin:16px auto 32px; padding:24px 28px;
 border:1px solid transparent; border-radius:24px;
 background:linear-gradient(155deg,#191C21 5%,#202129 72%,#25212F) padding-box,
 linear-gradient(135deg,#5DAAA6,#424857 38%,#79619A 77%,#43CDE6) border-box;
 box-shadow:0 20px 65px #00000030;
}
.hv-brand {display:flex;align-items:center;gap:12px;color:#F4F4F8;font-size:19px;font-weight:650;}
.hv-brand img {width:38px;height:38px;}
.hv-brand small {display:block;color:#A7ABB8;font-size:12px;font-weight:400;margin-top:2px;}
.hv-hero {text-align:center;padding:24px 12px 12px;}
.hv-orb {width:96px;height:96px;margin:0 auto 24px;border-radius:28px;display:grid;place-items:center;
 background:radial-gradient(circle at 20% 10%,#384757,#2D263F 80%);border:1px solid #5C526B;box-shadow:0 0 60px #AE8FFF14;}
.hv-orb img {width:74px;height:74px;}
.hv-kicker {color:#B6A9CB;font-size:12px;letter-spacing:2px;text-transform:uppercase;margin-bottom:12px;}
.st-key-hakunaviz_workspace .hv-hero h1 {font-size:clamp(30px,3.2vw,44px);font-weight:550;letter-spacing:-1.3px;margin:0;padding:0 0 14px;line-height:1.15;}
.hv-hero p {max-width:480px;margin:0 auto;color:#AFB3C0;font-size:15px;line-height:1.65;}
.st-key-hakunaviz_suggestions {max-width:730px;margin:0 auto 12px;justify-content:center;}
.st-key-hakunaviz_suggestions button {border:1px solid #43434E;border-radius:24px;background:#22242A;color:#DADCE6;padding:8px 16px;}
.st-key-hakunaviz_suggestions button:hover {border-color:#A48BCB;background:#302C3C;}
.st-key-hakunaviz_suggestions button p {font-size:13px;}
.st-key-hakunaviz_composer {padding-top:18px;border-top:1px solid #35353F;}
.st-key-hakunaviz_workspace .st-key-hakunaviz_prompt {border-radius:17px;}
.st-key-hakunaviz_privacy p {font-size:12px;color:#A2A6B3;text-align:center;line-height:1.6;}
.st-key-hakunaviz_toolbar {padding-bottom:14px;border-bottom:1px solid #35353F;}
@media(max-width:640px) {
 .st-key-hakunaviz_workspace {padding:18px 14px;margin:0 auto 16px;border-radius:18px;}
 .hv-hero {padding:30px 0 16px;}
 .hv-orb {width:80px;height:80px;margin-bottom:20px;}
}
</style>"""
