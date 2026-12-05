"""
Generate a professional, presentation-ready PowerPoint (.pptx) and PDF
for showing to the faculty/evaluator (Dr. Aparna Junnarkar).
No speaker scripts or notes on slides. Clean, high-impact design.
"""

import os
import sys
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE

SLIDE_WIDTH = Inches(13.333)
SLIDE_HEIGHT = Inches(7.5)

COLOR_DARK_NAVY = RGBColor(15, 23, 42)
COLOR_PRIMARY_BLUE = RGBColor(30, 58, 138)
COLOR_ACCENT_BLUE = RGBColor(37, 99, 235)
COLOR_TEXT_MAIN = RGBColor(30, 41, 59)
COLOR_TEXT_MUTED = RGBColor(100, 116, 139)
COLOR_WHITE = RGBColor(255, 255, 255)
COLOR_CARD_BG = RGBColor(248, 250, 252)
COLOR_BORDER_LIGHT = RGBColor(226, 232, 240)
COLOR_PASS_GREEN = RGBColor(16, 185, 129)

def add_header(slide, title_text, category_text="Computer Networks Laboratory (CSE20110) — LCA-3 Mini-Project"):
    header_box = slide.shapes.add_textbox(Inches(0.8), Inches(0.4), Inches(11.733), Inches(1.1))
    tf = header_box.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_top = tf.margin_right = tf.margin_bottom = 0
    
    p_cat = tf.paragraphs[0]
    p_cat.text = category_text.upper()
    p_cat.font.name = "Calibri"
    p_cat.font.size = Pt(10.5)
    p_cat.font.bold = True
    p_cat.font.color.rgb = COLOR_ACCENT_BLUE
    p_cat.space_after = Pt(2)
    
    p_title = tf.add_paragraph()
    p_title.text = title_text
    p_title.font.name = "Calibri"
    p_title.font.size = Pt(22)
    p_title.font.bold = True
    p_title.font.color.rgb = COLOR_PRIMARY_BLUE

def create_card(slide, left, top, width, height, bg_color=COLOR_CARD_BG, border_color=COLOR_BORDER_LIGHT):
    shape = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, left, top, width, height)
    shape.fill.solid()
    shape.fill.fore_color.rgb = bg_color
    if border_color:
        shape.line.color.rgb = border_color
        shape.line.width = Pt(1.5)
    else:
        shape.line.fill.background()
    return shape

def style_table(table, header_bg=COLOR_PRIMARY_BLUE):
    for cell in table.rows[0].cells:
        cell.fill.solid()
        cell.fill.fore_color.rgb = header_bg
        for p in cell.text_frame.paragraphs:
            p.alignment = PP_ALIGN.LEFT
            for r in p.runs:
                r.font.name = "Calibri"
                r.font.size = Pt(11)
                r.font.bold = True
                r.font.color.rgb = COLOR_WHITE
                
    for row_idx in range(1, len(table.rows)):
        row = table.rows[row_idx]
        bg = RGBColor(248, 250, 252) if (row_idx % 2 == 1) else COLOR_WHITE
        for cell in row.cells:
            cell.fill.solid()
            cell.fill.fore_color.rgb = bg
            for p in cell.text_frame.paragraphs:
                p.alignment = PP_ALIGN.LEFT
                for r in p.runs:
                    r.font.name = "Calibri"
                    r.font.size = Pt(10)
                    r.font.color.rgb = COLOR_TEXT_MAIN

def build_presentation():
    prs = Presentation()
    prs.slide_width = SLIDE_WIDTH
    prs.slide_height = SLIDE_HEIGHT
    blank_layout = prs.slide_layouts[6]
    
    s1 = prs.slides.add_slide(blank_layout)
    
    banner = s1.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0), Inches(0), SLIDE_WIDTH, Inches(1.8))
    banner.fill.solid()
    banner.fill.fore_color.rgb = COLOR_PRIMARY_BLUE
    banner.line.fill.background()
    
    tf_b = banner.text_frame
    tf_b.vertical_anchor = MSO_ANCHOR.MIDDLE
    tf_b.margin_left = Inches(0.8)
    p_b1 = tf_b.paragraphs[0]
    p_b1.text = "DEPARTMENT OF COMPUTER ENGINEERING AND TECHNOLOGY"
    p_b1.font.name = "Calibri"
    p_b1.font.size = Pt(13)
    p_b1.font.bold = True
    p_b1.font.color.rgb = RGBColor(191, 219, 254)
    
    p_b2 = tf_b.add_paragraph()
    p_b2.text = "MIT WORLD PEACE UNIVERSITY, PUNE — ACADEMIC YEAR 2026–2027"
    p_b2.font.name = "Calibri"
    p_b2.font.size = Pt(11)
    p_b2.font.color.rgb = COLOR_WHITE
    
    title_box = s1.shapes.add_textbox(Inches(0.8), Inches(2.1), Inches(11.733), Inches(1.8))
    tf_t = title_box.text_frame
    tf_t.word_wrap = True
    
    p_sub = tf_t.paragraphs[0]
    p_sub.text = "MINI PROJECT PRESENTATION — COMPUTER NETWORKS LABORATORY (CSE20110)"
    p_sub.font.name = "Calibri"
    p_sub.font.size = Pt(12)
    p_sub.font.bold = True
    p_sub.font.color.rgb = COLOR_ACCENT_BLUE
    p_sub.space_after = Pt(4)
    
    p_main = tf_t.add_paragraph()
    p_main.text = "Secure LAN Chat and Multiplexed File Transfer Suite\n(Enterprise E2EE v4.5)"
    p_main.font.name = "Calibri"
    p_main.font.size = Pt(28)
    p_main.font.bold = True
    p_main.font.color.rgb = COLOR_DARK_NAVY
    
    card_team = create_card(s1, Inches(0.8), Inches(4.3), Inches(7.5), Inches(2.6))
    tf_team = card_team.text_frame
    tf_team.margin_left = Inches(0.3)
    tf_team.margin_top = Inches(0.2)
    
    p_th = tf_team.paragraphs[0]
    p_th.text = "PROJECT TEAM (Group No. 01 | Panel D | Batch 01)"
    p_th.font.name = "Calibri"
    p_th.font.size = Pt(12)
    p_th.font.bold = True
    p_th.font.color.rgb = COLOR_PRIMARY_BLUE
    p_th.space_after = Pt(8)
    
    students = [
        ("Anurag Ranjan", "1262243134", "Cryptographic Architecture & Streaming File Engine"),
        ("Prateek Verma", "1262243059", "TCP Relay Server, UDP Discovery & SQLite Database"),
        ("Vinay Srinivasa", "1262243121", "Asynchronous CLI Client & Wireshark Wire Analysis"),
        ("Priyanshu Singh", "1262243106", "Tkinter Desktop GUI, Audio Notes & User Experience")
    ]
    for name, prn, role in students:
        p_s = tf_team.add_paragraph()
        p_s.text = f"•  {name} ({prn}) — {role}"
        p_s.font.name = "Calibri"
        p_s.font.size = Pt(10.5)
        p_s.font.color.rgb = COLOR_TEXT_MAIN
        p_s.space_after = Pt(3)
        
    card_guide = create_card(s1, Inches(8.5), Inches(4.3), Inches(4.033), Inches(2.6))
    tf_guide = card_guide.text_frame
    tf_guide.margin_left = Inches(0.3)
    tf_guide.margin_top = Inches(0.2)
    
    p_gh = tf_guide.paragraphs[0]
    p_gh.text = "PROJECT GUIDANCE"
    p_gh.font.name = "Calibri"
    p_gh.font.size = Pt(12)
    p_gh.font.bold = True
    p_gh.font.color.rgb = COLOR_PRIMARY_BLUE
    p_gh.space_after = Pt(12)
    
    p_gn = tf_guide.add_paragraph()
    p_gn.text = "Dr. Aparna Junnarkar"
    p_gn.font.name = "Calibri"
    p_gn.font.size = Pt(14)
    p_gn.font.bold = True
    p_gn.font.color.rgb = COLOR_DARK_NAVY
    
    p_gd = tf_guide.add_paragraph()
    p_gd.text = "Project Guide & Course Faculty\nDepartment of Computer Engineering and Technology\nMIT World Peace University, Pune"
    p_gd.font.name = "Calibri"
    p_gd.font.size = Pt(10.5)
    p_gd.font.color.rgb = COLOR_TEXT_MUTED
    p_gd.space_before = Pt(4)
    
    s2 = prs.slides.add_slide(blank_layout)
    add_header(s2, "Problem Statement & Project Objectives")
    
    card_prob = create_card(s2, Inches(0.8), Inches(1.7), Inches(5.6), Inches(5.2))
    tf_p = card_prob.text_frame
    tf_p.margin_left = Inches(0.3)
    tf_p.margin_top = Inches(0.3)
    tf_p.word_wrap = True
    
    p_ph = tf_p.paragraphs[0]
    p_ph.text = "Core Challenges with Cloud Collaboration"
    p_ph.font.name = "Calibri"
    p_ph.font.size = Pt(13)
    p_ph.font.bold = True
    p_ph.font.color.rgb = COLOR_PRIMARY_BLUE
    p_ph.space_after = Pt(12)
    
    problems = [
        ("Internet Dependency & WAN Leakage", "Standard tools (Slack, Teams) route all LAN traffic through public cloud servers. Unusable during WAN outages and impossible in air-gapped environments."),
        ("Server-Side Eavesdropping Risk", "Centralized relays decrypt message payloads, exposing corporate and research communications to server compromises or database leaks."),
        ("Memory Exhaustion & Chat Freezing", "Naive socket scripts buffer entire files in RAM, causing Out-Of-Memory (OOM) crashes and head-of-line blocking that freezes active chat channels.")
    ]
    for title, desc in problems:
        p_t = tf_p.add_paragraph()
        p_t.text = f"❌  {title}"
        p_t.font.name = "Calibri"
        p_t.font.size = Pt(11)
        p_t.font.bold = True
        p_t.font.color.rgb = RGBColor(185, 28, 28)
        p_t.space_before = Pt(6)
        
        p_d = tf_p.add_paragraph()
        p_d.text = desc
        p_d.font.name = "Calibri"
        p_d.font.size = Pt(10)
        p_d.font.color.rgb = COLOR_TEXT_MAIN
        p_d.space_after = Pt(6)
        
    card_obj = create_card(s2, Inches(6.8), Inches(1.7), Inches(5.733), Inches(5.2))
    tf_o = card_obj.text_frame
    tf_o.margin_left = Inches(0.3)
    tf_o.margin_top = Inches(0.3)
    tf_o.word_wrap = True
    
    p_oh = tf_o.paragraphs[0]
    p_oh.text = "Engineered Project Objectives"
    p_oh.font.name = "Calibri"
    p_oh.font.size = Pt(13)
    p_oh.font.bold = True
    p_oh.font.color.rgb = COLOR_PRIMARY_BLUE
    p_oh.space_after = Pt(12)
    
    objectives = [
        ("O1: Complete LAN Autonomy", "Zero internet dependency; automatic server discovery via UDP broadcast (Port 5051)."),
        ("O2: AES-256-GCM Transport Security", "Every TCP frame authenticated and encrypted using PBKDF2-HMAC-SHA256 (200k iterations)."),
        ("O3: Zero-Knowledge End-to-End Encryption", "Private messages, files, and voice notes encrypted via pairwise X25519 ECDH + HKDF."),
        ("O4: Multiplexed 64 KB File Streaming", "Disk-to-disk chunking keeping RAM flat (<30 MB) with streaming SHA-256 verification."),
        ("O5: Directory Traversal Sanitization", "Automated path stripping to secure filesystem roots from ../ traversal attacks.")
    ]
    for oid, odesc in objectives:
        p_ot = tf_o.add_paragraph()
        p_ot.text = f"✔  {oid}"
        p_ot.font.name = "Calibri"
        p_ot.font.size = Pt(11)
        p_ot.font.bold = True
        p_ot.font.color.rgb = COLOR_PRIMARY_BLUE
        p_ot.space_before = Pt(4)
        
        p_od = tf_o.add_paragraph()
        p_od.text = odesc
        p_od.font.name = "Calibri"
        p_od.font.size = Pt(10)
        p_od.font.color.rgb = COLOR_TEXT_MAIN
        p_od.space_after = Pt(4)
        
    s3 = prs.slides.add_slide(blank_layout)
    add_header(s3, "System Architecture & Dual-Layer Cryptographic Design")
    
    card_arch = create_card(s3, Inches(0.8), Inches(1.7), Inches(5.7), Inches(5.2))
    tf_a = card_arch.text_frame
    tf_a.margin_left = Inches(0.3)
    tf_a.margin_top = Inches(0.3)
    tf_a.word_wrap = True
    
    p_ah = tf_a.paragraphs[0]
    p_ah.text = "Relay Server & Transport Endpoints"
    p_ah.font.name = "Calibri"
    p_ah.font.size = Pt(13)
    p_ah.font.bold = True
    p_ah.font.color.rgb = COLOR_PRIMARY_BLUE
    p_ah.space_after = Pt(10)
    
    arch_points = [
        ("UDP Discovery Responder (Port 5051)", "Listens for broadcast token LANCHAT_DISCOVER and returns server TCP port."),
        ("Multi-Threaded TCP Relay (Port 5050)", "Non-blocking client worker threads handling multiplexed message dispatching."),
        ("Public Key Registry (X25519)", "Distributes raw public keys via USERLIST without holding corresponding private keys."),
        ("Channel Router & SQLite Database", "Routes group channels (#general, #dev) and persists audit logs in lan_chat.db."),
        ("Heartbeat Watchdog", "15-second ping sweeps; prunes stale connections after 60 seconds of inactivity.")
    ]
    for title, desc in arch_points:
        p_t = tf_a.add_paragraph()
        p_t.text = f"•  {title}"
        p_t.font.name = "Calibri"
        p_t.font.size = Pt(11)
        p_t.font.bold = True
        p_t.font.color.rgb = COLOR_DARK_NAVY
        p_t.space_before = Pt(3)
        
        p_d = tf_a.add_paragraph()
        p_d.text = desc
        p_d.font.name = "Calibri"
        p_d.font.size = Pt(9.5)
        p_d.font.color.rgb = COLOR_TEXT_MAIN
        p_d.space_after = Pt(4)
        
    card_cr = create_card(s3, Inches(6.8), Inches(1.7), Inches(5.733), Inches(5.2))
    tf_cr = card_cr.text_frame
    tf_cr.margin_left = Inches(0.3)
    tf_cr.margin_top = Inches(0.3)
    tf_cr.word_wrap = True
    
    p_crh = tf_cr.paragraphs[0]
    p_crh.text = "Cryptographic Primitives & Framing Specification"
    p_crh.font.name = "Calibri"
    p_crh.font.size = Pt(13)
    p_crh.font.bold = True
    p_crh.font.color.rgb = COLOR_PRIMARY_BLUE
    p_crh.space_after = Pt(8)
    
    shape_t = s3.shapes.add_table(5, 3, Inches(7.0), Inches(2.3), Inches(5.333), Inches(2.6))
    t_cr = shape_t.table
    t_cr.columns[0].width = Inches(1.5)
    t_cr.columns[1].width = Inches(1.7)
    t_cr.columns[2].width = Inches(2.133)
    
    t_cr_headers = ["Layer / Function", "Standard / Primitive", "Parameters & Role"]
    for i, h in enumerate(t_cr_headers):
        t_cr.rows[0].cells[i].text = h
    t_cr_data = [
        ["Transport Encryption", "AES-256-GCM (NIST SP 800-38D)", "256-bit key, 12B nonce, 16B tag per frame"],
        ["Passphrase KDF", "PBKDF2-HMAC-SHA256", "200,000 iterations, 32B transport key"],
        ["Key Agreement (E2EE)", "X25519 ECDH (RFC 7748)", "Ephemeral curve points, pairwise secret"],
        ["Session KDF", "HKDF-SHA256 (RFC 5869)", "Uniform 32B AES key from raw ECDH"]
    ]
    for r_idx, row in enumerate(t_cr_data):
        for c_idx, val in enumerate(row):
            t_cr.rows[r_idx+1].cells[c_idx].text = val
    style_table(t_cr)
    
    p_wf = tf_cr.add_paragraph()
    p_wf.text = "Wire Framing Layout:"
    p_wf.font.name = "Calibri"
    p_wf.font.size = Pt(11)
    p_wf.font.bold = True
    p_wf.font.color.rgb = COLOR_PRIMARY_BLUE
    p_wf.space_before = Pt(160)
    
    p_wfd = tf_cr.add_paragraph()
    p_wfd.text = "[ Length (4B) ] || [ Nonce (12B) ] || [ AES-256-GCM Encrypted JSON Frame + Tag (16B) ]"
    p_wfd.font.name = "Consolas"
    p_wfd.font.size = Pt(9.5)
    p_wfd.font.bold = True
    p_wfd.font.color.rgb = COLOR_ACCENT_BLUE
    
    s4 = prs.slides.add_slide(blank_layout)
    add_header(s4, "Implementation Structure & Technical Solutions")
    
    shape_mt = s4.shapes.add_table(5, 3, Inches(0.8), Inches(1.7), Inches(11.733), Inches(2.6))
    tbl_m = shape_mt.table
    tbl_m.columns[0].width = Inches(2.2)
    tbl_m.columns[1].width = Inches(3.6)
    tbl_m.columns[2].width = Inches(5.933)
    
    m_headers = ["Module File", "Key Primitives & Classes", "Engineering Responsibilities & Functions"]
    for i, h in enumerate(m_headers):
        tbl_m.rows[0].cells[i].text = h
    m_data = [
        ["crypto_utils.py", "AESGCM, X25519, HKDF, PBKDF2, WinMM", "Length-prefixed framing, key derivation, 64 KB chunking, streaming SHA-256, path sanitization, WinMM audio."],
        ["server.py", "TCP Dispatcher, UDP Responder, SQLite3", "Non-blocking multi-threaded relay, public key directory, room routing, 15s presence watchdog, lan_chat.db persistence."],
        ["gui_client.py", "Tkinter, Thread Marshalling, WinMM", "Modern dark-theme desktop UI, channel tabs, unread message badges, incoming DM quick-switch alert, inline audio player."],
        ["client.py", "Asynchronous CLI, ANSI Mutex", "Terminal client, non-clobbering prompt redraw (\\r\\033[K), live progress meters (MB/s & ETA), slash commands."]
    ]
    for r_idx, row in enumerate(m_data):
        for c_idx, val in enumerate(row):
            tbl_m.rows[r_idx+1].cells[c_idx].text = val
    style_table(tbl_m)
    
    c1 = create_card(s4, Inches(0.8), Inches(4.6), Inches(3.7), Inches(2.3))
    tf1 = c1.text_frame
    tf1.margin_left = Inches(0.2)
    tf1.margin_top = Inches(0.2)
    tf1.word_wrap = True
    p1 = tf1.paragraphs[0]
    p1.text = "1. Stream Segmentation"
    p1.font.bold = True
    p1.font.size = Pt(11)
    p1.font.color.rgb = COLOR_PRIMARY_BLUE
    p1.space_after = Pt(4)
    p1d = tf1.add_paragraph()
    p1d.text = "TCP provides an unsegmented byte stream. Implemented 4-byte big-endian length prefix with exact-read loops and a 50MB sanity check to prevent framing errors."
    p1d.font.size = Pt(9.5)
    p1d.font.color.rgb = COLOR_TEXT_MAIN
    
    c2 = create_card(s4, Inches(4.8), Inches(4.6), Inches(3.7), Inches(2.3))
    tf2 = c2.text_frame
    tf2.margin_left = Inches(0.2)
    tf2.margin_top = Inches(0.2)
    tf2.word_wrap = True
    p2 = tf2.paragraphs[0]
    p2.text = "2. UI Thread Marshalling"
    p2.font.bold = True
    p2.font.size = Pt(11)
    p2.font.color.rgb = COLOR_PRIMARY_BLUE
    p2.space_after = Pt(4)
    p2d = tf2.add_paragraph()
    p2d.text = "Direct widget updates from socket threads cause Tkinter deadlocks. Routed all network events through root.after(0, ...) to ensure thread-safe UI rendering."
    p2d.font.size = Pt(9.5)
    p2d.font.color.rgb = COLOR_TEXT_MAIN
    
    c3 = create_card(s4, Inches(8.8), Inches(4.6), Inches(3.733), Inches(2.3))
    tf3 = c3.text_frame
    tf3.margin_left = Inches(0.2)
    tf3.margin_top = Inches(0.2)
    tf3.word_wrap = True
    p3 = tf3.paragraphs[0]
    p3.text = "3. Disk-to-Disk Streaming"
    p3.font.bold = True
    p3.font.size = Pt(11)
    p3.font.color.rgb = COLOR_PRIMARY_BLUE
    p3.space_after = Pt(4)
    p3d = tf3.add_paragraph()
    p3d.text = "Files are partitioned into 64 KB blocks and streamed straight from disk to wire to destination disk. RAM stays flat (<30 MB) regardless of multi-gigabyte file size."
    p3d.font.size = Pt(9.5)
    p3d.font.color.rgb = COLOR_TEXT_MAIN
    
    s5 = prs.slides.add_slide(blank_layout)
    add_header(s5, "Testing, Empirical Results & Objective Achievement")
    
    shape_tt = s5.shapes.add_table(8, 5, Inches(0.8), Inches(1.7), Inches(11.733), Inches(4.2))
    tbl_t = shape_tt.table
    tbl_t.columns[0].width = Inches(1.0)
    tbl_t.columns[1].width = Inches(2.5)
    tbl_t.columns[2].width = Inches(2.6)
    tbl_t.columns[3].width = Inches(4.633)
    tbl_t.columns[4].width = Inches(1.0)
    
    t_headers = ["Test ID", "Evaluation Scope", "Expected Security Behavior", "Empirical Observation / Evidence", "Result"]
    for i, h in enumerate(t_headers):
        tbl_t.rows[0].cells[i].text = h
    t_data = [
        ["T1", "UDP Broadcast Discovery", "Locates server without IP entry", "Broadcast token LANCHAT_DISCOVER returned server TCP 5050; zero-config join.", "Pass"],
        ["T2", "TCP Transport Encryption", "Zero plaintext visible on wire", "Wireshark capture on port 5050 showed high-entropy payloads (Entropy > 7.98).", "Pass"],
        ["T3", "Zero-Knowledge Database", "Relay stores no private plaintexts", "SQLite audit: SELECT * FROM messages shows only [E2EE Private Message].", "Pass"],
        ["T4", "SHA-256 Tamper Rejection", "Receiver aborts on altered bytes", "Single-byte corrupted chunk triggered immediate [Hash Mismatch] rejection.", "Pass"],
        ["T5", "RAM Overhead (2GB File)", "Memory consumption stays bounded", "Process RAM flatlined at 18–24 MB during multi-gigabyte transfer.", "Pass"],
        ["T6", "Directory Traversal Attack", "Sanitize malicious path strings", "Input ../../windows/system32/evil.exe stripped safely to downloads/evil.exe.", "Pass"],
        ["T7", "Channel Isolation & DMs", "Separate histories; cross-room alerts", "Histories remained isolated; incoming DM displayed alert badge & quick switch.", "Pass"]
    ]
    for r_idx, row in enumerate(t_data):
        for c_idx, val in enumerate(row):
            tbl_t.rows[r_idx+1].cells[c_idx].text = val
    style_table(tbl_t)
    
    for row_idx in range(1, len(tbl_t.rows)):
        cell_status = tbl_t.rows[row_idx].cells[4]
        for p in cell_status.text_frame.paragraphs:
            p.alignment = PP_ALIGN.CENTER
            for r in p.runs:
                r.font.bold = True
                r.font.color.rgb = COLOR_PASS_GREEN
                
    card_ft = create_card(s5, Inches(0.8), Inches(6.1), Inches(11.733), Inches(0.8))
    tf_ft = card_ft.text_frame
    tf_ft.margin_left = Inches(0.3)
    tf_ft.margin_top = Inches(0.15)
    p_ft = tf_ft.paragraphs[0]
    p_ft.text = "✔  Objective Achievement Status: All six objectives (O1 through O6) verified and achieved on live network captures. Academic integrity: No throughput benchmarks claimed since formal comparative benchmarks were not recorded."
    p_ft.font.name = "Calibri"
    p_ft.font.size = Pt(10)
    p_ft.font.bold = True
    p_ft.font.color.rgb = COLOR_PRIMARY_BLUE
    
    s6 = prs.slides.add_slide(blank_layout)
    add_header(s6, "Live Working Demonstration Procedure")
    
    steps = [
        ("Step 1: Zero-Config Discovery", "1. Launch server.py on relay machine.\n2. Open gui_client.py on workstations.\n3. Click 'Auto-Discover' to automatically bind to the server without entering IP."),
        ("Step 2: Dual-Layer Encrypted Chat", "1. Send broadcast message in #general.\n2. Select @Bob to trigger X25519 key exchange.\n3. Send E2EE Direct Message.\n4. Show Wireshark capture of port 5050 (all encrypted)."),
        ("Step 3: Streaming File Transfer", "1. Select confidential file to send to Bob.\n2. Observe live 64 KB chunk progress meter.\n3. Receiver writes directly to downloads/.\n4. Streaming SHA-256 integrity digest verified."),
        ("Step 4: Zero-Knowledge Verification", "1. Run sqlite3 lan_chat.db on server.\n2. Execute: SELECT * FROM messages;\n3. Private message text displays only [E2EE Private Message].\n4. Server holds zero plaintext.")
    ]
    for idx, (stitle, sbody) in enumerate(steps):
        left = Inches(0.8 + idx * 2.98)
        card_s = create_card(s6, left, Inches(1.7), Inches(2.8), Inches(4.4))
        tf_s = card_s.text_frame
        tf_s.margin_left = Inches(0.2)
        tf_s.margin_top = Inches(0.2)
        tf_s.word_wrap = True
        
        ps_h = tf_s.paragraphs[0]
        ps_h.text = stitle
        ps_h.font.name = "Calibri"
        ps_h.font.size = Pt(11)
        ps_h.font.bold = True
        ps_h.font.color.rgb = COLOR_PRIMARY_BLUE
        ps_h.space_after = Pt(8)
        
        for line in sbody.split("\n"):
            ps_b = tf_s.add_paragraph()
            ps_b.text = line
            ps_b.font.name = "Calibri"
            ps_b.font.size = Pt(9.5)
            ps_b.font.color.rgb = COLOR_TEXT_MAIN
            ps_b.space_after = Pt(4)
            
    card_eval = create_card(s6, Inches(0.8), Inches(6.3), Inches(11.733), Inches(0.7))
    tf_ev = card_eval.text_frame
    tf_ev.margin_left = Inches(0.3)
    tf_ev.margin_top = Inches(0.12)
    p_ev = tf_ev.paragraphs[0]
    p_ev.text = "🎯 Demonstration Success Criteria: Recipient gets verified file matching sender's SHA-256 digest; Wire capture and Server SQLite database show zero plaintext."
    p_ev.font.name = "Calibri"
    p_ev.font.size = Pt(10.5)
    p_ev.font.bold = True
    p_ev.font.color.rgb = COLOR_PRIMARY_BLUE
    
    s7 = prs.slides.add_slide(blank_layout)
    add_header(s7, "Conclusion, Future Scope & Team Contributions")
    
    card_sum = create_card(s7, Inches(0.8), Inches(1.7), Inches(5.6), Inches(5.2))
    tf_sm = card_sum.text_frame
    tf_sm.margin_left = Inches(0.3)
    tf_sm.margin_top = Inches(0.25)
    tf_sm.word_wrap = True
    
    p_smh = tf_sm.paragraphs[0]
    p_smh.text = "Project Summary & Practical Impact"
    p_smh.font.name = "Calibri"
    p_smh.font.size = Pt(12)
    p_smh.font.bold = True
    p_smh.font.color.rgb = COLOR_PRIMARY_BLUE
    p_smh.space_after = Pt(8)
    
    summary_pts = [
        ("Core Outcome", "Delivered an autonomous, dual-layer encrypted communication and streaming file suite running strictly over local sockets with zero cloud dependency."),
        ("Target Applications", "Academic research labs, confidential corporate facilities, examination testing environments, and tactical air-gapped field deployments."),
        ("Acknowledged Limitations", "Shared passphrase with fixed application salt; public keys distributed without out-of-band fingerprint verification."),
        ("Future Enhancements", "Integration of Messaging Layer Security (MLS) for group E2EE, out-of-band safety number QR verification, and monotonic frame sequence counters.")
    ]
    for st, sd in summary_pts:
        p_t = tf_sm.add_paragraph()
        p_t.text = f"•  {st}:"
        p_t.font.name = "Calibri"
        p_t.font.size = Pt(10.5)
        p_t.font.bold = True
        p_t.font.color.rgb = COLOR_DARK_NAVY
        p_t.space_before = Pt(3)
        
        p_d = tf_sm.add_paragraph()
        p_d.text = sd
        p_d.font.name = "Calibri"
        p_d.font.size = Pt(9.5)
        p_d.font.color.rgb = COLOR_TEXT_MAIN
        p_d.space_after = Pt(4)
        
    card_tc = create_card(s7, Inches(6.8), Inches(1.7), Inches(5.733), Inches(5.2))
    tf_tc = card_tc.text_frame
    tf_tc.margin_left = Inches(0.3)
    tf_tc.margin_top = Inches(0.25)
    tf_tc.word_wrap = True
    
    p_tch = tf_tc.paragraphs[0]
    p_tch.text = "Individual Engineering Contributions"
    p_tch.font.name = "Calibri"
    p_tch.font.size = Pt(12)
    p_tch.font.bold = True
    p_tch.font.color.rgb = COLOR_PRIMARY_BLUE
    p_tch.space_after = Pt(8)
    
    team_work = [
        ("Prateek Verma (1262243059)", "Server relay core engineering, multi-threaded TCP socket multiplexer, UDP discovery responder, SQLite schema and audit logging, heartbeat watchdog."),
        ("Anurag Ranjan (1262243134)", "Cryptographic architecture (PBKDF2, AES-256-GCM, X25519 ECDH, HKDF), 64 KB chunked streaming file engine, streaming SHA-256 verification, path sanitization."),
        ("Vinay Srinivasa (1262243121)", "Asynchronous CLI client implementation, non-clobbering ANSI console mutex (\\r\\033[K), Wireshark packet capture analysis, empirical test matrix execution."),
        ("Priyanshu Singh (1262243106)", "Tkinter desktop GUI design, multi-channel tab isolation, unread message badges, incoming DM alert banner with quick-switch, native WinMM voice notes.")
    ]
    for mem, work in team_work:
        p_m = tf_tc.add_paragraph()
        p_m.text = f"✔  {mem}"
        p_m.font.name = "Calibri"
        p_m.font.size = Pt(10.5)
        p_m.font.bold = True
        p_m.font.color.rgb = COLOR_PRIMARY_BLUE
        p_m.space_before = Pt(3)
        
        p_w = tf_tc.add_paragraph()
        p_w.text = work
        p_w.font.name = "Calibri"
        p_w.font.size = Pt(9.5)
        p_w.font.color.rgb = COLOR_TEXT_MAIN
        p_w.space_after = Pt(4)
        
    output_pptx = "Secure_LAN_Chat_Presentation.pptx"
    prs.save(output_pptx)
    print(f"Successfully created PPTX: {output_pptx}")
    
    try:
        import win32com.client
        powerpoint = win32com.client.Dispatch("PowerPoint.Application")
        pptx_path = os.path.abspath(output_pptx)
        pdf_path = os.path.abspath("Secure_LAN_Chat_Presentation.pdf")
        deck = powerpoint.Presentations.Open(pptx_path, WithWindow=False)
        deck.SaveAs(pdf_path, 32)
        deck.Close()
        powerpoint.Quit()
        print(f"Successfully converted PPTX to PDF via PowerPoint COM: {pdf_path}")
    except Exception as e:
        print(f"PowerPoint COM conversion notice: {e}")

if __name__ == "__main__":
    build_presentation()
