"""
Generate professional Presentation Handout / Slide Deck Document in DOCX and PDF
for: Secure LAN Chat and Multiplexed File Transfer Suite (Enterprise E2EE v4.5)
Mini-Project Presentation (CSE20110)
"""

import os
import sys
import docx
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_ALIGN_VERTICAL
from docx.oxml import parse_xml, OxmlElement
from docx.oxml.ns import nsdecls, qn
import docx2pdf

def set_cell_background(cell, hex_color):
    shading_xml = f'<w:shd {nsdecls("w")} w:fill="{hex_color}"/>'
    cell._tc.get_or_add_tcPr().append(parse_xml(shading_xml))

def set_cell_margins(cell, top=140, bottom=140, left=180, right=180):
    tcPr = cell._tc.get_or_add_tcPr()
    tcMar = parse_xml(f'<w:tcMar {nsdecls("w")}><w:top w:w="{top}" w:type="dxa"/><w:bottom w:w="{bottom}" w:type="dxa"/><w:left w:w="{left}" w:type="dxa"/><w:right w:w="{right}" w:type="dxa"/></w:tcMar>')
    tcPr.append(tcMar)

def set_table_borders(table, color="D3D3D3"):
    tblPr = table._tbl.tblPr
    borders = parse_xml(
        f'<w:tblBorders {nsdecls("w")}>'
        f'<w:top w:val="single" w:sz="6" w:space="0" w:color="{color}"/>'
        f'<w:left w:val="none"/>'
        f'<w:bottom w:val="single" w:sz="8" w:space="0" w:color="1E3A8A"/>'
        f'<w:right w:val="none"/>'
        f'<w:insideH w:val="single" w:sz="4" w:space="0" w:color="{color}"/>'
        f'<w:insideV w:val="none"/>'
        f'</w:tblBorders>'
    )
    tblPr.append(borders)

def format_table(table, col_widths, headers, rows_data):
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    set_table_borders(table)
    
    hdr_cells = table.rows[0].cells
    for i, h_text in enumerate(headers):
        hdr_cells[i].text = h_text
        set_cell_background(hdr_cells[i], "1E3A8A")
        set_cell_margins(hdr_cells[i], top=120, bottom=120, left=140, right=140)
        p = hdr_cells[i].paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.LEFT
        p.paragraph_format.space_before = Pt(2)
        p.paragraph_format.space_after = Pt(2)
        for r in p.runs:
            r.font.name = "Calibri"
            r.font.size = Pt(9.5)
            r.font.bold = True
            r.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)
            
    for r_idx, r_data in enumerate(rows_data):
        row_cells = table.add_row().cells
        bg_col = "F8FAFC" if (r_idx % 2 == 1) else "FFFFFF"
        for c_idx, val in enumerate(r_data):
            row_cells[c_idx].text = str(val)
            set_cell_background(row_cells[c_idx], bg_col)
            set_cell_margins(row_cells[c_idx], top=90, bottom=90, left=140, right=140)
            p = row_cells[c_idx].paragraphs[0]
            p.alignment = WD_ALIGN_PARAGRAPH.LEFT
            p.paragraph_format.space_before = Pt(1)
            p.paragraph_format.space_after = Pt(1)
            for r in p.runs:
                r.font.name = "Calibri"
                r.font.size = Pt(9)
                r.font.color.rgb = RGBColor(0x33, 0x41, 0x55)
                if c_idx == 0:
                    r.font.bold = True
                    
    for row in table.rows:
        for idx, width in enumerate(col_widths):
            row.cells[idx].width = Inches(width)

def add_slide_box(doc, slide_num, slide_title, duration, content_func, speaker_notes=""):
    tbl = doc.add_table(rows=1, cols=1)
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    cell = tbl.cell(0, 0)
    set_cell_background(cell, "FFFFFF")
    set_cell_margins(cell, top=160, bottom=160, left=220, right=220)
    
    tcPr = cell._tc.get_or_add_tcPr()
    borders = parse_xml(
        f'<w:tcBorders {nsdecls("w")}>'
        f'<w:top w:val="single" w:sz="12" w:space="0" w:color="1E3A8A"/>'
        f'<w:left w:val="single" w:sz="12" w:space="0" w:color="1E3A8A"/>'
        f'<w:bottom w:val="single" w:sz="12" w:space="0" w:color="1E3A8A"/>'
        f'<w:right w:val="single" w:sz="12" w:space="0" w:color="1E3A8A"/>'
        f'</w:tcBorders>'
    )
    tcPr.append(borders)
    
    p_hdr = cell.paragraphs[0]
    p_hdr.paragraph_format.space_before = Pt(2)
    p_hdr.paragraph_format.space_after = Pt(4)
    
    r_num = p_hdr.add_run(f"SLIDE {slide_num}  |  ")
    r_num.font.name = "Calibri"
    r_num.font.size = Pt(10)
    r_num.font.bold = True
    r_num.font.color.rgb = RGBColor(0x25, 0x63, 0xEB)
    
    r_title = p_hdr.add_run(slide_title)
    r_title.font.name = "Calibri"
    r_title.font.size = Pt(13)
    r_title.font.bold = True
    r_title.font.color.rgb = RGBColor(0x0F, 0x17, 0x2A)
    
    r_dur = p_hdr.add_run(f"    (Target: {duration})")
    r_dur.font.name = "Calibri"
    r_dur.font.size = Pt(9.5)
    r_dur.font.italic = True
    r_dur.font.color.rgb = RGBColor(0x64, 0x74, 0x8B)
    
    p_sep = cell.add_paragraph()
    p_sep.paragraph_format.space_before = Pt(0)
    p_sep.paragraph_format.space_after = Pt(6)
    r_line = p_sep.add_run("―" * 55)
    r_line.font.size = Pt(8)
    r_line.font.color.rgb = RGBColor(0xCB, 0xD5, 0xE1)
    
    content_func(cell)
    
    p_spacer = doc.add_paragraph()
    p_spacer.paragraph_format.space_before = Pt(4)
    p_spacer.paragraph_format.space_after = Pt(10)

def add_bullet_to_cell(cell, text, bold_prefix=""):
    p = cell.add_paragraph(style='List Bullet')
    p.paragraph_format.space_after = Pt(2)
    p.paragraph_format.line_spacing = 1.1
    if bold_prefix:
        r_b = p.add_run(bold_prefix)
        r_b.font.name = "Calibri"
        r_b.font.size = Pt(9.5)
        r_b.font.bold = True
        r_b.font.color.rgb = RGBColor(0x1E, 0x29, 0x3B)
    r = p.add_run(text)
    r.font.name = "Calibri"
    r.font.size = Pt(9.5)
    r.font.color.rgb = RGBColor(0x33, 0x41, 0x55)

def build_presentation_deck():
    doc = docx.Document()
    
    for section in doc.sections:
        section.top_margin = Inches(0.75)
        section.bottom_margin = Inches(0.75)
        section.left_margin = Inches(0.8)
        section.right_margin = Inches(0.8)
        
    p_header = doc.add_paragraph()
    p_header.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_header.paragraph_format.space_before = Pt(8)
    p_header.paragraph_format.space_after = Pt(2)
    r = p_header.add_run("DEPARTMENT OF COMPUTER ENGINEERING AND TECHNOLOGY | MIT WORLD PEACE UNIVERSITY")
    r.font.name = "Calibri"
    r.font.size = Pt(10)
    r.font.bold = True
    r.font.color.rgb = RGBColor(0x64, 0x74, 0x8B)
    
    p_title = doc.add_paragraph()
    p_title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_title.paragraph_format.space_before = Pt(4)
    p_title.paragraph_format.space_after = Pt(14)
    r = p_title.add_run("Mini-Project Oral Examination & Slide Deck Manual\nSecure LAN Chat and Multiplexed File Transfer Suite (Enterprise E2EE v4.5)")
    r.font.name = "Calibri"
    r.font.size = Pt(16)
    r.font.bold = True
    r.font.color.rgb = RGBColor(0x1E, 0x3A, 0x8A)
    
    def slide1_content(c):
        p1 = c.add_paragraph()
        p1.paragraph_format.space_after = Pt(4)
        r = p1.add_run("Secure LAN Chat & Multiplexed File Transfer Suite (Enterprise E2EE v4.5)")
        r.font.bold = True
        r.font.size = Pt(11)
        r.font.color.rgb = RGBColor(0x1E, 0x3A, 0x8A)
        
        add_bullet_to_cell(c, "Course: Computer Networks Laboratory (CSE20110) | LCA-3 Mini-Project Evaluation")
        add_bullet_to_cell(c, "Group No. 01 | Panel D | Batch 01 | Academic Year 2026–2027")
        add_bullet_to_cell(c, "Faculty Guide: Dr. Aparna Junnarkar (Project Guide & Course Faculty)")
        
        tbl_t = c.add_table(rows=1, cols=4)
        format_table(tbl_t, [1.6, 1.6, 1.6, 1.6], ["Prateek Verma", "Anurag Ranjan", "Vinay Srinivasa", "Priyanshu Singh"], [
            ["PRN: 1262243059", "PRN: 1262243134", "PRN: 1262243121", "PRN: 1262243106"],
            ["Server & UDP Core", "Crypto & Stream File", "CLI & Wire Testing", "GUI & UX Media"]
        ])
        
    s1_script = (
        "\"Good morning respected faculty. Our project is the Secure LAN Chat and Multiplexed File Transfer Suite (v4.5), "
        "a self-contained local network communication platform engineered with a zero-knowledge dual-layer cryptographic design. "
        "I am Anurag Ranjan, presenting alongside my teammates Prateek Verma, Priyanshu Singh, and Vinay Srinivasa under the guidance "
        "of Dr. Aparna Junnarkar. We will walk through the architecture, security mechanics, and live verification results.\""
    )
    add_slide_box(doc, 1, "Project Title & Team Credentials", "15 Seconds", slide1_content, s1_script)
    
    def slide2_content(c):
        add_bullet_to_cell(c, "Collaboration apps (Slack, Teams) route LAN packets through public WAN clouds; unusable in air-gapped or offline networks.", bold_prefix="Internet Dependency & WAN Leakage: ")
        add_bullet_to_cell(c, "Central relay servers decrypt messages, creating catastrophic single-point data leaks in case of compromise.", bold_prefix="Server-Side Eavesdropping Risk: ")
        add_bullet_to_cell(c, "Naive socket transfer scripts buffer entire files in RAM, causing OOM crashes and blocking chat threads.", bold_prefix="Memory Spikes & Chat Freezing: ")
        
        p_obj = c.add_paragraph()
        p_obj.paragraph_format.space_before = Pt(4)
        p_obj.paragraph_format.space_after = Pt(2)
        r = p_obj.add_run("Measurable Project Objectives:")
        r.font.bold = True
        r.font.size = Pt(9.5)
        r.font.color.rgb = RGBColor(0x1E, 0x3A, 0x8A)
        
        add_bullet_to_cell(c, "O1: 100% LAN autonomy with zero-config UDP broadcast auto-discovery (Port 5051).")
        add_bullet_to_cell(c, "O2: Outer transport encryption via AES-256-GCM keyed by PBKDF2-HMAC-SHA256 (200k iter).")
        add_bullet_to_cell(c, "O3: Zero-knowledge End-to-End Encryption (E2EE) for private DMs, files, and voice notes via X25519 & HKDF.")
        add_bullet_to_cell(c, "O4: 64 KB disk-to-disk streaming file engine keeping RAM flat (<30 MB) with SHA-256 integrity.")
        add_bullet_to_cell(c, "O5: Automatic directory traversal sanitization protecting local filesystem roots.")
        
    s2_script = (
        "\"Modern corporate tools like Teams or Slack suffer from external cloud dependencies: they require active WAN access, "
        "route local data outside the building, and expose message plaintexts to the relay operator. Furthermore, basic socket scripts "
        "often buffer full files into RAM, freezing the chat stream. Our scope solves this on a local IP subnet: we set 5 rigorous "
        "objectives including zero-configuration UDP discovery, full-stream AES-256-GCM framing, zero-knowledge E2EE for private data, "
        "and 64 KB chunked disk-to-disk file streaming with SHA-256 verification.\""
    )
    add_slide_box(doc, 2, "Problem Statement & Project Objectives", "40 Seconds", slide2_content, s2_script)
    
    def slide3_content(c):
        add_bullet_to_cell(c, "UDP Discovery Responder (5051) + Multi-threaded TCP Multiplexer (5050) + SQLite Audit (lan_chat.db).", bold_prefix="Relay Server: ")
        add_bullet_to_cell(c, "Outer Layer (Cluster-Wide): AES-256-GCM with 12-byte random nonces and 16-byte authentication tags protects all wire frames against passive sniffer snooping.", bold_prefix="Transport Layer: ")
        add_bullet_to_cell(c, "Inner Layer (Zero-Knowledge E2EE): Ephemeral X25519 ECDH key agreement derives 256-bit pairwise keys via HKDF-SHA256. The relay server blindly routes opaque ciphertext.", bold_prefix="E2EE Layer: ")
        add_bullet_to_cell(c, "Endpoints: Server on 0.0.0.0:5050 (TCP) / 5051 (UDP); clients on DHCP assigned LAN addresses.", bold_prefix="Addressing: ")
        
        p_frame = c.add_paragraph()
        p_frame.paragraph_format.space_before = Pt(3)
        p_frame.paragraph_format.space_after = Pt(2)
        r = p_frame.add_run("Nested Wire Framing:")
        r.font.bold = True
        r.font.size = Pt(9.5)
        r.font.color.rgb = RGBColor(0x25, 0x63, 0xEB)
        
        add_bullet_to_cell(c, "Wire Format: [ Length (4B) ] || [ Nonce (12B) ] || [ AES-256-GCM Encrypted JSON Frame + Tag (16B) ]")
        add_bullet_to_cell(c, "Inner DM Payload: Base64( 12B Nonce || AES-256-GCM(K_session, Plaintext) )")
        
    s3_script = (
        "\"This slide demonstrates our dual-layer network topology. When a client boots, it emits a broadcast datagram LANCHAT_DISCOVER "
        "to UDP 5051. The server replies with its TCP port 5050. The client establishes a full-duplex TCP stream where every single frame "
        "is length-prefixed and protected by AES-256-GCM. The red cryptographic innovation is our dual-layer E2EE: clients exchange "
        "ephemeral X25519 public keys on connection. When Alice sends a DM, file, or voice note to Bob, she encrypts it under their shared "
        "pairwise key before wrapping it in the transport frame. The relay server routes the packet blindly and records only opaque ciphertext.\""
    )
    add_slide_box(doc, 3, "Proposed Architecture & Cryptographic Design", "45 Seconds", slide3_content, s3_script)
    
    def slide4_content(c):
        tbl_m = c.add_table(rows=1, cols=3)
        format_table(tbl_m, [1.5, 2.3, 2.6], ["Source Module", "Core Components", "Engineered Responsibilities"], [
            ["crypto_utils.py", "AESGCM, X25519, HKDF, PBKDF2, WinMM", "Framing protocol, key derivation, streaming SHA-256, path sanitization, audio."],
            ["server.py", "TCP Dispatcher, UDP Responder, SQLite", "Blind packet relay, public key directory, channel router, 15s heartbeat watchdog."],
            ["gui_client.py", "Tkinter, Thread Marshalling, WinMM", "Desktop interface, channel tabs, unread badges, quick-switch alert banner, audio."],
            ["client.py", "Asynchronous CLI, ANSI Mutex", "Terminal client, non-clobbering prompt redraw (\\r\\033[K), live progress meters."]
        ])
        
        p_flw = c.add_paragraph()
        p_flw.paragraph_format.space_before = Pt(4)
        p_flw.paragraph_format.space_after = Pt(2)
        r = p_flw.add_run("Key Technical Engineering Solved:")
        r.font.bold = True
        r.font.size = Pt(9.5)
        r.font.color.rgb = RGBColor(0x1E, 0x3A, 0x8A)
        
        add_bullet_to_cell(c, "Exact-Read Socket Loop: Solved TCP byte concatenation and fragmentation via a robust 4-byte big-endian length prefix.", bold_prefix="Stream Framing: ")
        add_bullet_to_cell(c, "Thread Marshalling: Eliminated Tkinter widget deadlocks by routing all background network callbacks through self.after(0, ...).", bold_prefix="UI Concurrency: ")
        add_bullet_to_cell(c, "Streaming File Engine: Divided files into 64 KB blocks, streaming disk-to-disk without accumulating in RAM.", bold_prefix="File Pipeline: ")
        
    s4_script = (
        "\"The codebase is structured into four core Python modules without heavy external binaries. In crypto_utils.py, we implement "
        "the cryptographic primitives and an exact-read socket loop with a 50 megabyte sanity limit. In server.py, dedicated worker threads "
        "handle concurrent clients and maintain presence heartbeats. For the frontend, gui_client.py provides a dark-themed desktop experience. "
        "A critical engineering obstacle we resolved was thread synchronization: background socket threads touching Tkinter widgets caused "
        "sporadic freezing, which we solved by marshaling all UI updates through self.after(0). In client.py, we resolved asynchronous input "
        "clobbering using ANSI carriage-return redraws locked behind a threading mutex.\""
    )
    add_slide_box(doc, 4, "Implementation & Technical Working", "55 Seconds", slide4_content, s4_script)
    
    def slide5_content(c):
        tbl_res = c.add_table(rows=1, cols=4)
        format_table(tbl_res, [0.8, 2.0, 2.8, 0.8], ["Test", "Validation Scope", "Empirical Observation / Evidence", "Status"], [
            ["T1", "UDP Auto-Discovery", "Broadcast token to 255.255.255.255 returned server IP:5050; instant join.", "Pass"],
            ["T2", "TCP Wire Encryption", "Wireshark capture on port 5050 showed uniform random bytes (Entropy > 7.98).", "Pass"],
            ["T3", "Zero-Knowledge Database", "lan_chat.db inspection: private messages stored solely as [E2EE Private Message].", "Pass"],
            ["T4", "SHA-256 Tamper Reject", "Single-byte corrupted chunk triggered immediate [Hash Mismatch] drop.", "Pass"],
            ["T5", "Memory Overhead Profile", "Memory profiler flatlined at 18–24 MB during multi-gigabyte transfers.", "Pass"],
            ["T6", "Path Traversal Injection", "../../windows/system32/evil.exe stripped safely to downloads/evil.exe.", "Pass"],
            ["T7", "Channel Isolation & DMs", "Histories remained segregated; incoming DM triggered banner with quick-switch.", "Pass"]
        ])
        
        p_res = c.add_paragraph()
        p_res.paragraph_format.space_before = Pt(4)
        p_res.paragraph_format.space_after = Pt(2)
        r = p_res.add_run("Summary of Achievement:")
        r.font.bold = True
        r.font.size = Pt(9.5)
        r.font.color.rgb = RGBColor(0x1E, 0x3A, 0x8A)
        add_bullet_to_cell(c, "All objectives O1 through O6 achieved and empirically validated on live Wireshark traces.")
        add_bullet_to_cell(c, "Strict integrity: No throughput claims are made as no formal benchmarks were run, upholding academic honesty.")
        
    s5_script = (
        "\"Here is our experimental test matrix. Test T1 verified discovery: Wireshark captures on UDP 5051 confirmed immediate broadcast "
        "responses without manual IP entry. Test T2 proved transport opacity: capturing port 5050 revealed high-entropy bytes with zero plaintext "
        "usernames or message strings. Test T3 confirmed zero-knowledge secrecy: inspecting the server SQLite database showed that private messages "
        "are stored solely as opaque ciphertext. In T4 and T5, tampering a chunk caused instant rejection via SHA-256, while memory usage remained "
        "flat below 30 megabytes. In T6, malicious ../ traversal strings were completely stripped to evil.exe, and T7 confirmed flawless tab isolation. "
        "All objectives O1 through O6 have been achieved.\""
    )
    add_slide_box(doc, 5, "Testing, Empirical Results & Validation", "50 Seconds", slide5_content, s5_script)
    
    def slide6_content(c):
        add_bullet_to_cell(c, "Start server.py on host machine; start gui_client.py on two workstations (Alice & Bob). Click 'Auto-Discover' to establish instant socket connection without typing IP addresses.", bold_prefix="Step 1 - Zero-Config Discovery: ")
        add_bullet_to_cell(c, "Alice sends a broadcast message in #general, then selects @Bob to initiate a zero-knowledge E2EE session. Concurrently capture TCP 5050 in Wireshark to demonstrate opaque on-wire frames.", bold_prefix="Step 2 - Encrypted Messaging: ")
        add_bullet_to_cell(c, "Alice sends a confidential file to Bob. Observe live chunk progress meters and real-time streaming SHA-256 checksum computation on completion.", bold_prefix="Step 3 - Multiplexed File Transfer: ")
        add_bullet_to_cell(c, "Execute SELECT * FROM messages WHERE is_private = 1; on the server. Highlight that the server stores only [E2EE Private Message], proving complete zero-knowledge isolation.", bold_prefix="Step 4 - Database Audit Inspection: ")
        
        p_crit = c.add_paragraph()
        p_crit.paragraph_format.space_before = Pt(4)
        p_crit.paragraph_format.space_after = Pt(2)
        r = p_crit.add_run("Success Evaluation Criteria:")
        r.font.bold = True
        r.font.size = Pt(9.5)
        r.font.color.rgb = RGBColor(0x1E, 0x3A, 0x8A)
        add_bullet_to_cell(c, "Bob receives the verified file matching Alice's SHA-256 hash.")
        add_bullet_to_cell(c, "Zero plaintext appears in Wireshark packet payloads or the server database.")
        
    s6_script = (
        "\"For our live demonstration: Step 1, we start the server and launch two clients, clicking Auto-Discover to showcase zero-configuration "
        "LAN discovery. Step 2, Alice sends Bob an end-to-end encrypted private message and streams a file. In Wireshark, filtering on tcp.port 5050 "
        "shows that every frame is encrypted and tamper-resistant. Step 3, Bob's client writes the file directly to disk, verifying its SHA-256 digest. "
        "Finally, in Step 4, we query the SQLite database live on the server to show that the administrator sees only the placeholder [E2EE Private Message], "
        "proving that the relay has zero access to private communication.\""
    )
    add_slide_box(doc, 6, "Live Working Demonstration Procedure", "65 Seconds", slide6_content, s6_script)
    
    def slide7_content(c):
        add_bullet_to_cell(c, "Delivered an autonomous, dual-layer encrypted communication and streaming file suite running strictly on local network sockets.", bold_prefix="Project Outcome: ")
        add_bullet_to_cell(c, "Targeted for university laboratories, enterprise confidential facilities, and tactical air-gapped field deployments.", bold_prefix="Applications: ")
        add_bullet_to_cell(c, "Shared passphrase with fixed application salt; public keys lack out-of-band fingerprint safety numbers.", bold_prefix="System Limitations: ")
        add_bullet_to_cell(c, "Implementation of Messaging Layer Security (MLS) for group E2EE, safety numbers, and monotonic frame sequence counters.", bold_prefix="Future Scope: ")
        
        p_team = c.add_paragraph()
        p_team.paragraph_format.space_before = Pt(3)
        p_team.paragraph_format.space_after = Pt(2)
        r = p_team.add_run("Individual Engineering Contributions:")
        r.font.bold = True
        r.font.size = Pt(9.5)
        r.font.color.rgb = RGBColor(0x1E, 0x3A, 0x8A)
        
        tbl_c = c.add_table(rows=1, cols=2)
        format_table(tbl_c, [3.2, 3.2], ["Student Name & PRN", "Delivered Technical Components"], [
            ["Prateek Verma (1262243059)", "Server core, multi-threaded TCP relay, UDP responder, SQLite database."],
            ["Anurag Ranjan (1262243134)", "Cryptographic engine (AES-GCM/X25519/HKDF), streaming file engine, path security."],
            ["Vinay Srinivasa (1262243121)", "Asynchronous CLI client, ANSI console redraw, Wireshark verification."],
            ["Priyanshu Singh (1262243106)", "Tkinter desktop client, tab isolation, DM notification banners, voice player."]
        ])
        
        p_ai = c.add_paragraph()
        p_ai.paragraph_format.space_before = Pt(3)
        p_ai.paragraph_format.space_after = Pt(1)
        r_ai = p_ai.add_run("AI Usage: Claude / Antigravity assisted with technical structuring and language formatting from project logs. All test results were executed and verified by the team.")
        r_ai.font.size = Pt(8.5)
        r_ai.font.italic = True
        r_ai.font.color.rgb = RGBColor(0x64, 0x74, 0x8B)
        
    s7_script = (
        "\"To conclude: we have proven that enterprise-grade security, zero-knowledge privacy, and high-performance file streaming can "
        "be achieved using pure Python sockets without cloud dependency. The architecture is ideally suited for university labs, secure enterprises, "
        "and tactical environments. Our key contributions are distributed across server architecture by Prateek, cryptographic and file engines by Anurag, "
        "CLI and network verification by Vinay, and desktop GUI and audio integration by Priyanshu. Thank you, and we now welcome your questions.\""
    )
    add_slide_box(doc, 7, "Conclusion, Future Scope & Team Contributions", "30 Seconds", slide7_content, s7_script)
    
    def slide8_content(c):
        add_bullet_to_cell(c, "[1] J. Postel, “User Datagram Protocol,” RFC 768, IETF, Aug. 1980.")
        add_bullet_to_cell(c, "[2] W. M. Eddy, Ed., “Transmission Control Protocol (TCP),” RFC 9293, IETF, Aug. 2022.")
        add_bullet_to_cell(c, "[3] M. Dworkin, “Recommendation for Block Cipher Modes of Operation: Galois/Counter Mode (GCM) and GMAC,” NIST SP 800-38D, Nov. 2007.")
        add_bullet_to_cell(c, "[4] D. J. Bernstein, “Curve25519: New Diffie-Hellman speed records,” in Public Key Cryptography – PKC 2006, LNCS vol. 3958, pp. 207–228, 2006.")
        add_bullet_to_cell(c, "[5] A. Langley, M. Hamburg, S. Turner, “Elliptic Curves for Security,” RFC 7748, IETF, Jan. 2016.")
        add_bullet_to_cell(c, "[6] H. Krawczyk and P. Eronen, “HMAC-based Extract-and-Expand Key Derivation Function (HKDF),” RFC 5869, IETF, May 2010.")
        add_bullet_to_cell(c, "[7] K. Moriarty, B. Kaliski, A. Rusch, “PKCS #5: Password-Based Cryptography Specification Version 2.1,” RFC 8018, IETF, Jan. 2017.")
        add_bullet_to_cell(c, "[8] National Institute of Standards and Technology, “Secure Hash Standard (SHS),” FIPS PUB 180-4, Aug. 2015.")
        
    s8_script = "\"Backup slide available for technical viva questions on RFC protocol specifications and NIST cryptographic standards.\""
    add_slide_box(doc, 8, "Technical References & Standards (Backup Slide)", "As Needed", slide8_content, s8_script)
    
    output_docx = "Secure_LAN_Chat_Presentation_Deck.docx"
    output_pdf = "Secure_LAN_Chat_Presentation_Deck.pdf"
    
    doc.save(output_docx)
    print(f"Successfully generated Presentation DOCX: {output_docx}")
    
    try:
        docx2pdf.convert(output_docx, output_pdf)
        print(f"Successfully converted Presentation to PDF: {output_pdf}")
    except Exception as e:
        print(f"PDF conversion failed: {e}")

if __name__ == "__main__":
    build_presentation_deck()
