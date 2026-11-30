"""Scoped presentation for the Hakunaviz workspace."""
STYLE = """<style>
.st-key-hakunaviz_workspace {
 max-width:1120px; margin:16px auto 32px; padding:24px 28px;
 border:1px solid transparent; border-radius:24px;
 background:linear-gradient(155deg,#ffffff,#fcfbfe) padding-box,
 linear-gradient(135deg,#cbdccd,#d8d2e4) border-box;
 box-shadow:0 20px 65px #263c2d0d;
}
.hv-brand {display:flex;align-items:center;gap:12px;color:#192b24;font-size:19px;font-weight:650;}
.hv-brand img {width:38px;height:38px;}
.hv-brand small {display:block;color:#52655b;font-size:12px;font-weight:400;margin-top:2px;}
.hv-hero {text-align:center;padding:24px 12px 12px;}
.hv-orb {width:96px;height:96px;margin:0 auto 24px;border-radius:28px;display:grid;place-items:center;
 background:radial-gradient(circle at 20% 10%,#f1faf5,#eee8f7 80%);border:1px solid #d8cde4;box-shadow:0 0 60px #AE8FFF14;}
.hv-orb img {width:74px;height:74px;}
.hv-kicker {color:#68547e;font-size:12px;letter-spacing:2px;text-transform:uppercase;margin-bottom:12px;}
.st-key-hakunaviz_workspace .hv-hero h1 {font-size:clamp(30px,3.2vw,44px);font-weight:550;letter-spacing:-1.3px;margin:0;padding:0 0 14px;line-height:1.15;}
.hv-hero p {max-width:480px;margin:0 auto;color:#52655b;font-size:15px;line-height:1.65;}
.st-key-hakunaviz_suggestions {max-width:730px;margin:0 auto 12px;justify-content:center;}
.st-key-hakunaviz_suggestions button {border:1px solid #dbe4dd;border-radius:24px;background:#ffffff;color:#243a2e;padding:8px 16px;}
.st-key-hakunaviz_suggestions button:hover {border-color:#A48BCB;background:#f3eef8;}
.st-key-hakunaviz_suggestions button p {font-size:13px;}
.st-key-hakunaviz_composer {padding-top:18px;border-top:1px solid #dbe4dd;}
.st-key-hakunaviz_workspace .st-key-hakunaviz_prompt {border-radius:17px;}
.st-key-hakunaviz_privacy p {font-size:12px;color:#52655b;text-align:center;line-height:1.6;}
.st-key-hakunaviz_toolbar {padding-bottom:14px;border-bottom:1px solid #dbe4dd;}
@media(max-width:640px) {
 .st-key-hakunaviz_workspace {padding:18px 14px;margin:0 auto 16px;border-radius:18px;}
 .hv-hero {padding:30px 0 16px;}
 .hv-orb {width:80px;height:80px;margin-bottom:20px;}
}
</style>"""
