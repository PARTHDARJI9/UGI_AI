import os
import re

file_path = r"c:\Users\Admin\OneDrive\Desktop\UGI_AI\mobile\static\index.html"

with open(file_path, "r", encoding="utf-8") as f:
    content = f.read()

# 1. Update body styling to have moving grid
css_additions = """
/* ANIMATIONS ADDED */
@keyframes gridMove {
    0% { background-position: 0 0; }
    100% { background-position: 30px 30px; }
}

@keyframes glitch-anim-1 {
    0% { clip: rect(20px, 9999px, 85px, 0); transform: skew(0.5deg); }
    20% { clip: rect(65px, 9999px, 15px, 0); transform: skew(-0.5deg); }
    40% { clip: rect(43px, 9999px, 50px, 0); transform: skew(0.2deg); }
    60% { clip: rect(10px, 9999px, 30px, 0); transform: skew(-0.2deg); }
    80% { clip: rect(80px, 9999px, 45px, 0); transform: skew(0.8deg); }
    100% { clip: rect(30px, 9999px, 70px, 0); transform: skew(-0.8deg); }
}

@keyframes glitch-anim-2 {
    0% { clip: rect(15px, 9999px, 90px, 0); transform: skew(-0.5deg); }
    20% { clip: rect(55px, 9999px, 25px, 0); transform: skew(0.5deg); }
    40% { clip: rect(33px, 9999px, 60px, 0); transform: skew(-0.2deg); }
    60% { clip: rect(5px, 9999px, 20px, 0); transform: skew(0.2deg); }
    80% { clip: rect(70px, 9999px, 35px, 0); transform: skew(-0.8deg); }
    100% { clip: rect(20px, 9999px, 80px, 0); transform: skew(0.8deg); }
}

@keyframes breatheGlow {
    0%, 100% { box-shadow: 0 0 10px var(--neon-blue-dim); border-color: var(--glass-border); }
    50% { box-shadow: 0 0 25px var(--neon-blue); border-color: var(--neon-blue); }
}

@keyframes floatElement {
    0% { transform: translateY(0px); }
    50% { transform: translateY(-5px); }
    100% { transform: translateY(0px); }
}

@keyframes floatOrb {
    0% { transform: translate(0, 0) scale(1); }
    100% { transform: translate(50px, 50px) scale(1.5); }
}

/* Apply new animations */
body {
    animation: gridMove 2s linear infinite;
}

.stat-card {
    animation: breatheGlow 4s infinite ease-in-out;
}
.stat-card:nth-child(even) {
    animation-delay: 2s;
}

.glitch::before, .glitch::after {
    content: attr(data-text);
    position: absolute; top: 0; left: 0; width: 100%; height: 100%;
}
.glitch::before {
    left: 2px; text-shadow: -1px 0 var(--danger);
    animation: glitch-anim-1 2.5s infinite linear alternate-reverse;
}
.glitch::after {
    left: -2px; text-shadow: -1px 0 var(--success);
    animation: glitch-anim-2 3s infinite linear alternate-reverse;
}

.control-card {
    transition: all 0.3s cubic-bezier(0.175, 0.885, 0.32, 1.275);
}
.control-card:hover {
    transform: scale(1.05) translateY(-5px);
    box-shadow: 0 10px 20px rgba(0, 243, 255, 0.3);
    border-color: var(--neon-blue);
}

.hologram-container {
    animation: floatElement 4s infinite ease-in-out;
}

/* Background Animated Orbs */
.bg-particles {
    position: fixed; top: 0; left: 0; width: 100%; height: 100%; z-index: -1; pointer-events: none; overflow: hidden;
}
.orb {
    position: absolute; border-radius: 50%; filter: blur(60px); opacity: 0.4;
    animation: floatOrb 8s infinite alternate ease-in-out;
}
.orb-1 { width: 300px; height: 300px; background: var(--neon-blue); top: -100px; left: -100px; }
.orb-2 { width: 400px; height: 400px; background: var(--danger); bottom: -150px; right: -150px; animation-delay: -4s; }
.orb-3 { width: 250px; height: 250px; background: var(--success); top: 50%; left: 30%; animation-duration: 12s; opacity: 0.2; }
"""

# Insert CSS right before </style>
content = content.replace("</style>", css_additions + "\n</style>")

# Insert Orbs right after <body>
orbs_html = """
    <div class="bg-particles">
        <div class="orb orb-1"></div>
        <div class="orb orb-2"></div>
        <div class="orb orb-3"></div>
    </div>
"""
content = content.replace("<body>", "<body>" + orbs_html)

# Add version bump to js (just in case they need to refresh cache for anything else)
content = content.replace('src="/static/app.js?v=3"', 'src="/static/app.js?v=4"')

with open(file_path, "w", encoding="utf-8") as f:
    f.write(content)

print("index.html updated successfully with animations!")
