"""
Generate professional DOCX and PDF report for:
Secure LAN Chat and Multiplexed File Transfer Suite (Enterprise E2EE v4.5)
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

def set_cell_margins(cell, top=120, bottom=120, left=160, right=160):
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

def add_heading_styled(doc, text, level):
    h = doc.add_heading(text, level=level)
    h.paragraph_format.keep_with_next = True
    if level == 1:
        h.paragraph_format.space_before = Pt(16)
        h.paragraph_format.space_after = Pt(6)
        for r in h.runs:
            r.font.name = "Calibri"
            r.font.size = Pt(16)
            r.font.bold = True
            r.font.color.rgb = RGBColor(0x1E, 0x3A, 0x8A)
    elif level == 2:
        h.paragraph_format.space_before = Pt(12)
        h.paragraph_format.space_after = Pt(4)
        for r in h.runs:
            r.font.name = "Calibri"
            r.font.size = Pt(13)
            r.font.bold = True
            r.font.color.rgb = RGBColor(0x25, 0x63, 0xEB)
    elif level == 3:
        h.paragraph_format.space_before = Pt(8)
        h.paragraph_format.space_after = Pt(3)
        for r in h.runs:
            r.font.name = "Calibri"
            r.font.size = Pt(11.5)
            r.font.bold = True
            r.font.color.rgb = RGBColor(0x33, 0x41, 0x55)
    return h

def add_p(doc, text, bold_prefix="", italic=False, space_after=5):
    p = doc.add_paragraph()
    p.paragraph_format.space_after = Pt(space_after)
    p.paragraph_format.line_spacing = 1.15
    if bold_prefix:
        r_pre = p.add_run(bold_prefix)
        r_pre.font.name = "Calibri"
        r_pre.font.size = Pt(11)
        r_pre.font.bold = True
        r_pre.font.color.rgb = RGBColor(0x1F, 0x29, 0x37)
    r = p.add_run(text)
    r.font.name = "Calibri"
    r.font.size = Pt(11)
    r.font.italic = italic
    r.font.color.rgb = RGBColor(0x37, 0x41, 0x51)
    return p

def add_bullet(doc, text, bold_prefix=""):
    p = doc.add_paragraph(style='List Bullet')
    p.paragraph_format.space_after = Pt(3)
    p.paragraph_format.line_spacing = 1.15
    if bold_prefix:
        r_pre = p.add_run(bold_prefix)
        r_pre.font.name = "Calibri"
        r_pre.font.size = Pt(11)
        r_pre.font.bold = True
        r_pre.font.color.rgb = RGBColor(0x1F, 0x29, 0x37)
    r = p.add_run(text)
    r.font.name = "Calibri"
    r.font.size = Pt(11)
    r.font.color.rgb = RGBColor(0x37, 0x41, 0x51)
    return p

def add_code_block(doc, code_text):
    tbl = doc.add_table(rows=1, cols=1)
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    cell = tbl.cell(0, 0)
    set_cell_background(cell, "F8FAFC")
    set_cell_margins(cell, top=140, bottom=140, left=200, right=200)
    
    tcPr = cell._tc.get_or_add_tcPr()
    borders = parse_xml(
        f'<w:tcBorders {nsdecls("w")}>'
        f'<w:left w:val="single" w:sz="24" w:space="0" w:color="2563EB"/>'
        f'<w:top w:val="none"/>'
        f'<w:right w:val="none"/>'
        f'<w:bottom w:val="none"/>'
        f'</w:tcBorders>'
    )
    tcPr.append(borders)
    
    p = cell.paragraphs[0]
    p.paragraph_format.space_before = Pt(2)
    p.paragraph_format.space_after = Pt(2)
    p.paragraph_format.line_spacing = 1.05
    r = p.add_run(code_text)
    r.font.name = "Consolas"
    r.font.size = Pt(9.5)
    r.font.color.rgb = RGBColor(0x1E, 0x29, 0x3B)
    
    p_after = doc.add_paragraph()
    p_after.paragraph_format.space_before = Pt(2)
    p_after.paragraph_format.space_after = Pt(4)

def format_table(table, col_widths, headers, rows_data):
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    set_table_borders(table)
    
    hdr_cells = table.rows[0].cells
    for i, h_text in enumerate(headers):
        hdr_cells[i].text = h_text
        set_cell_background(hdr_cells[i], "1E3A8A")
        set_cell_margins(hdr_cells[i], top=140, bottom=140, left=140, right=140)
        p = hdr_cells[i].paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.LEFT
        p.paragraph_format.space_before = Pt(2)
        p.paragraph_format.space_after = Pt(2)
        for r in p.runs:
            r.font.name = "Calibri"
            r.font.size = Pt(10)
            r.font.bold = True
            r.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)
            
    for r_idx, r_data in enumerate(rows_data):
        row_cells = table.add_row().cells
        bg_col = "F8FAFC" if (r_idx % 2 == 1) else "FFFFFF"
        for c_idx, val in enumerate(r_data):
            row_cells[c_idx].text = str(val)
            set_cell_background(row_cells[c_idx], bg_col)
            set_cell_margins(row_cells[c_idx], top=100, bottom=100, left=140, right=140)
            p = row_cells[c_idx].paragraphs[0]
            p.alignment = WD_ALIGN_PARAGRAPH.LEFT
            p.paragraph_format.space_before = Pt(1)
            p.paragraph_format.space_after = Pt(1)
            for r in p.runs:
                r.font.name = "Calibri"
                r.font.size = Pt(9.5)
                r.font.color.rgb = RGBColor(0x33, 0x41, 0x55)
                if c_idx == 0:
                    r.font.bold = True
                    
    for row in table.rows:
        for idx, width in enumerate(col_widths):
            row.cells[idx].width = Inches(width)

def build_report():
    doc = docx.Document()
    
    for section in doc.sections:
        section.top_margin = Inches(1.0)
        section.bottom_margin = Inches(1.0)
        section.left_margin = Inches(1.0)
        section.right_margin = Inches(1.0)
        
    p_inst = doc.add_paragraph()
    p_inst.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_inst.paragraph_format.space_before = Pt(20)
    p_inst.paragraph_format.space_after = Pt(4)
    r = p_inst.add_run("DEPARTMENT OF COMPUTER ENGINEERING AND TECHNOLOGY\nMIT WORLD PEACE UNIVERSITY, PUNE")
    r.font.name = "Calibri"
    r.font.size = Pt(12)
    r.font.bold = True
    r.font.color.rgb = RGBColor(0x47, 0x55, 0x69)
    
    p_rep = doc.add_paragraph()
    p_rep.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_rep.paragraph_format.space_before = Pt(10)
    p_rep.paragraph_format.space_after = Pt(2)
    r = p_rep.add_run("MINI PROJECT REPORT\nComputer Networks Laboratory (CSE20110)\nLaboratory Continuous Assessment 3")
    r.font.name = "Calibri"
    r.font.size = Pt(13)
    r.font.bold = True
    r.font.color.rgb = RGBColor(0x1E, 0x3A, 0x8A)
    
    p_line = doc.add_paragraph()
    p_line.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p_line.add_run("―" * 38)
    r.font.color.rgb = RGBColor(0x25, 0x63, 0xEB)
    
    p_title = doc.add_paragraph()
    p_title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_title.paragraph_format.space_before = Pt(16)
    p_title.paragraph_format.space_after = Pt(20)
    r = p_title.add_run("Secure LAN Chat and Multiplexed File Transfer Suite\n(Enterprise E2EE v4.5)")
    r.font.name = "Calibri"
    r.font.size = Pt(22)
    r.font.bold = True
    r.font.color.rgb = RGBColor(0x0F, 0x17, 0x2A)
    
    p_sub = doc.add_paragraph()
    p_sub.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p_sub.add_run("Submitted by:")
    r.font.name = "Calibri"
    r.font.size = Pt(11)
    r.font.bold = True
    
    tbl_students = doc.add_table(rows=1, cols=3)
    tbl_students.alignment = WD_TABLE_ALIGNMENT.CENTER
    s_headers = ["Sr. No.", "Student Name", "PRN"]
    s_rows = [
        ["1", "Anurag Ranjan", "1262243134"],
        ["2", "Prateek Verma", "1262243059"],
        ["3", "Priyanshu Singh", "1262243106"],
        ["4", "Vinay Srinivasa", "1262243121"]
    ]
    format_table(tbl_students, [1.0, 3.2, 2.0], s_headers, s_rows)
    
    p_meta = doc.add_paragraph()
    p_meta.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_meta.paragraph_format.space_before = Pt(20)
    p_meta.paragraph_format.space_after = Pt(4)
    r = p_meta.add_run("Group No. 01   |   Panel D   |   Batch 01\nThird Year B.Tech. Computer Engineering and Technology")
    r.font.name = "Calibri"
    r.font.size = Pt(11)
    r.font.bold = True
    r.font.color.rgb = RGBColor(0x33, 0x41, 0x55)
    
    p_guide = doc.add_paragraph()
    p_guide.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_guide.paragraph_format.space_before = Pt(15)
    r = p_guide.add_run("Under the Guidance of\n")
    r.font.name = "Calibri"
    r.font.size = Pt(11)
    r_gname = p_guide.add_run("Dr. Aparna Junnarkar\n")
    r_gname.font.name = "Calibri"
    r_gname.font.size = Pt(13)
    r_gname.font.bold = True
    r_gname.font.color.rgb = RGBColor(0x1E, 0x3A, 0x8A)
    r_ay = p_guide.add_run("Academic Year 2026–2027\nDepartment of Computer Engineering and Technology")
    r_ay.font.name = "Calibri"
    r_ay.font.size = Pt(10.5)
    
    doc.add_page_break()
    
    add_heading_styled(doc, "CERTIFICATE", level=1)
    p_cert = doc.add_paragraph()
    p_cert.paragraph_format.line_spacing = 1.25
    p_cert.paragraph_format.space_before = Pt(14)
    p_cert.paragraph_format.space_after = Pt(14)
    r = p_cert.add_run(
        "This is to certify that the mini-project entitled “Secure LAN Chat and Multiplexed File Transfer Suite "
        "(Enterprise E2EE v4.5)” has been successfully carried out by the following students of Third Year B.Tech. "
        "Computer Engineering and Technology, Group No. 01, Panel D, Batch 01, under my guidance during the academic "
        "year 2026–2027."
    )
    r.font.name = "Calibri"
    r.font.size = Pt(11)
    
    tbl_cert = doc.add_table(rows=1, cols=3)
    format_table(tbl_cert, [1.0, 3.2, 2.0], ["Sr. No.", "Student Name", "PRN"], s_rows)
    
    p_subm = doc.add_paragraph()
    p_subm.paragraph_format.space_before = Pt(16)
    p_subm.paragraph_format.space_after = Pt(40)
    p_subm.paragraph_format.line_spacing = 1.2
    r = p_subm.add_run(
        "The report is submitted towards the partial fulfillment of the mini-project component of Laboratory "
        "Continuous Assessment 3 for the Computer Networks Laboratory (CSE20110) course."
    )
    r.font.name = "Calibri"
    r.font.size = Pt(11)
    
    tbl_sig = doc.add_table(rows=2, cols=2)
    tbl_sig.alignment = WD_TABLE_ALIGNMENT.CENTER
    set_table_borders(tbl_sig, color="FFFFFF")
    tbl_sig.rows[0].cells[0].paragraphs[0].text = "Date: ____________________\nPlace: Pune"
    tbl_sig.rows[0].cells[1].paragraphs[0].text = "______________________________\nDr. Aparna Junnarkar\nProject Guide & Course Faculty"
    tbl_sig.rows[0].cells[1].paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.RIGHT
    for r in tbl_sig.rows:
        for c in r.cells:
            for p in c.paragraphs:
                for run in p.runs:
                    run.font.name = "Calibri"
                    run.font.size = Pt(10.5)
                    run.font.color.rgb = RGBColor(0x1F, 0x29, 0x37)
                    
    doc.add_page_break()
    
    add_heading_styled(doc, "Acknowledgement", level=1)
    add_p(doc, 
        "We express our sincere gratitude to Dr. Aparna Junnarkar, project guide and course faculty for Computer "
        "Networks Laboratory (CSE20110), for valuable guidance on problem formulation, socket protocol design, and the "
        "verification criteria of this report. We thank the Department of Computer Engineering and Technology, MIT World Peace "
        "University, Pune, for providing the laboratory network environment. We also acknowledge the official documentation "
        "of Python, the cryptography library, SQLite, and Wireshark, as well as the RFC standards that served as the technical "
        "basis for our design."
    )
    
    add_heading_styled(doc, "Abstract", level=1)
    add_p(doc,
        "Collaboration tools used in corporate, academic, and laboratory networks frequently depend on external cloud servers. "
        "This architectural dependency renders them unusable during WAN/Internet outages, exposes confidential message payloads "
        "to third-party relay operators, and in naive socket implementations, causes out-of-memory bottlenecks by buffering entire "
        "files in memory. This project presents the Secure LAN Chat and Multiplexed File Transfer Suite (v4.5), a high-performance "
        "pure-Python system operating autonomously inside a local area network.\n\n"
        "Clients locate the relay server via a dynamic UDP broadcast discovery exchange (port 5051) and establish encrypted TCP sessions "
        "(port 5050) using length-prefixed framing. Every transport frame is protected with AES-256-GCM using keys derived from a shared "
        "passphrase via PBKDF2-HMAC-SHA256 (200,000 iterations). Private direct messages, files, and voice notes feature an autonomous "
        "second layer of End-to-End Encryption (E2EE) utilizing ephemeral X25519 Elliptic-Curve Diffie-Hellman key agreement and "
        "HKDF-SHA256, ensuring zero-knowledge relaying where the server stores solely ciphertext. Files stream in 64 KB disk-to-disk chunks "
        "with real-time SHA-256 verification, keeping RAM overhead flat under 30 MB regardless of file size. The suite includes a Tkinter "
        "desktop client, an asynchronous command-line client, SQLite persistence, and heartbeat presence tracking. Comprehensive validation "
        "with Wireshark and SQLite inspection demonstrated high-entropy on-wire frames, verified zero-knowledge DM privacy, and validated "
        "robust directory traversal sanitization."
    )
    add_p(doc, "LAN chat, socket programming, AES-256-GCM, X25519 ECDH, End-to-End Encryption, streaming file transfer, Wireshark, zero-knowledge relay.", bold_prefix="Keywords: ", italic=True)
    
    doc.add_page_break()
    
    add_heading_styled(doc, "Table of Contents", level=1)
    toc_data = [
        ["1", "Introduction and Project Objectives", "5"],
        ["  1.1", "Introduction and Background", "5"],
        ["  1.2", "Problem Statement", "5"],
        ["  1.3", "Scope & Assumptions", "6"],
        ["  1.4", "Objectives and Verification Methods", "6"],
        ["2", "Proposed Design and Requirements", "7"],
        ["  2.1", "Architecture and Network Topology", "7"],
        ["  2.2", "Tools and System Requirements", "8"],
        ["  2.3", "Addressing and Protocol Selection", "8"],
        ["  2.4", "Cryptographic Design & E2EE Mechanics", "9"],
        ["3", "Implementation and Technical Working", "11"],
        ["  3.1", "Methodology & Development Stages", "11"],
        ["  3.2", "Module Breakdown & Implementation Details", "11"],
        ["  3.3", "Protocol Mechanics and Packet Structures", "13"],
        ["  3.4", "Execution Procedure & Deployment", "15"],
        ["4", "Testing and Results", "16"],
        ["  4.1", "Test Plan and Validation Matrix", "16"],
        ["  4.2", "Results and Execution Evidence", "17"],
        ["  4.3", "Objective Achievement Matrix", "18"],
        ["5", "Discussion and Conclusion", "19"],
        ["  5.1", "Discussion and Comparative Analysis", "19"],
        ["  5.2", "Advantages and Applications", "19"],
        ["  5.3", "Limitations", "20"],
        ["  5.4", "Challenges and Troubleshooting", "20"],
        ["  5.5", "Future Scope", "21"],
        ["  5.6", "Conclusion", "21"],
        ["References", "Standards & Documentation References", "22"],
        ["AI Usage Declaration", "Formal AI Assistance Disclosure", "22"],
        ["Appendices", "Appendix A: Code | Appendix B: Packets | Appendix C: Contributions", "23"]
    ]
    tbl_toc = doc.add_table(rows=1, cols=3)
    format_table(tbl_toc, [0.8, 4.8, 0.8], ["Section", "Topic Description", "Page"], toc_data)
    
    doc.add_page_break()
    
    add_heading_styled(doc, "1 Introduction and Project Objectives", level=1)
    add_heading_styled(doc, "1.1 Introduction and Background", level=2)
    add_p(doc,
        "Local Area Networks (LANs) carry vital collaborative traffic in corporate facilities, university laboratories, and "
        "tactical deployments. Nevertheless, the overwhelming majority of modern messaging and file-sharing applications rely on "
        "centralized cloud servers. Consequently, LAN traffic must transit external Wide Area Network (WAN) gateways, rendering "
        "systems inoperable during internet outages and entirely infeasible in air-gapped environments.\n\n"
        "A robust, self-contained communication suite can be constructed directly upon native transport services of the TCP/IP suite. "
        "The User Datagram Protocol (UDP, RFC 768) provides connectionless datagram broadcast ideal for auto-discovering service endpoints "
        "without manual IP configuration. The Transmission Control Protocol (TCP, RFC 9293) guarantees ordered, reliable byte-stream delivery "
        "necessary for text messaging and binary file transfers, with application-level framing solving TCP stream boundary segmentation.\n\n"
        "Security is implemented using industry-standard, peer-reviewed cryptographic primitives: AES-256-GCM (NIST SP 800-38D) for "
        "authenticated framing, X25519 ECDH (RFC 7748) for asymmetric key agreement, HKDF (RFC 5869) for session key derivation, and "
        "PBKDF2-HMAC-SHA256 (RFC 8018) with 200,000 iterations for passphrase stretching."
    )
    
    add_heading_styled(doc, "1.2 Problem Statement", level=2)
    add_p(doc,
        "Cloud-dependent collaboration applications are fundamentally ill-suited for local networks that demand air-gapped autonomy, "
        "strict data privacy, and predictable bandwidth utilization. Three central problems motivate this project:"
    )
    add_bullet(doc, "Conventional tools route LAN traffic through public WAN gateways, causing total operational disruption during internet failures and exposing internal communications to external eavesdropping.", bold_prefix="1. Internet Dependency and WAN Leakage: ")
    add_bullet(doc, "Standard client-server architectures decrypt payloads at the central relay, exposing plaintext conversations and corporate files to compromised relay servers, rogue server operators, or database leaks.", bold_prefix="2. Server-Side Eavesdropping Risk: ")
    add_bullet(doc, "Naive socket transfer scripts buffer entire files in memory, crashing with Out-Of-Memory (OOM) exceptions on large payloads and causing severe head-of-line blocking that freezes active chat streams.", bold_prefix="3. High RAM Footprint & Transfer Blocking: ")
    
    add_heading_styled(doc, "1.3 Scope & Assumptions", level=2)
    add_p(doc,
        "Target Environment: The suite operates over a single IP subnet (Ethernet or Wi-Fi). One machine hosts the relay server, "
        "while client workstations run either the Tkinter desktop GUI or the asynchronous CLI.\n\n"
        "Assumptions: All authorized participants possess the LAN cluster passphrase distributed out-of-band. The server is trusted "
        "for packet routing and availability, but is treated as zero-knowledge and untrusted with private message contents.\n\n"
        "Boundaries: WAN routing and NAT traversal are out of scope. Group rooms rely on cluster-level transport encryption, while "
        "1-to-1 DMs, private files, and voice notes enforce dual-layer zero-knowledge E2EE."
    )
    
    add_heading_styled(doc, "1.4 Objectives and Verification Methods", level=2)
    tbl_obj = doc.add_table(rows=1, cols=3)
    obj_headers = ["Objective ID", "Specific Objective", "Verification Method"]
    obj_rows = [
        ["O1", "Autonomous LAN operation with zero cloud dependency; automatic UDP broadcast server discovery.", "T1: Wireshark capture of UDP 5051 broadcast discovery & reply."],
        ["O2", "Transport-layer encryption: protect every TCP frame with AES-256-GCM keyed via PBKDF2.", "T2: Wireshark capture of TCP 5050 verifying high-entropy payloads."],
        ["O3", "Zero-knowledge End-to-End Encryption (E2EE) for 1-to-1 DMs and private files (X25519 + HKDF).", "T3: Server database & log inspection verifying ciphertext-only storage."],
        ["O4", "Chunked disk-to-disk file streaming (64 KB) with bounded memory (<30 MB) and SHA-256 checks.", "T4, T5: File corruption detection & memory profiler flatline verification."],
        ["O5", "Directory traversal security: sanitize file paths to prevent arbitrary disk overwrites.", "T6: Traversal injection test with ../../ path strings."],
        ["O6", "Multi-channel isolated chat, live presence, typing notifications, and voice notes.", "T7: Functional UI evaluation across simultaneous client sessions."]
    ]
    format_table(tbl_obj, [1.1, 3.5, 1.8], obj_headers, obj_rows)
    
    doc.add_page_break()
    
    add_heading_styled(doc, "2 Proposed Design and Requirements", level=1)
    add_heading_styled(doc, "2.1 Architecture and Network Topology", level=2)
    add_p(doc,
        "The system employs a star topology over the local network. The central server orchestrates connection dispatching and "
        "public-key distribution without possessing decryption capability for private traffic. When a client boots, it generates "
        "an ephemeral X25519 key pair and announces its public key to the server directory upon joining."
    )
    add_code_block(doc,
        "+-------------------------------------------------------------------------+\n"
        "|                                 CLIENT A                                |\n"
        "|  [GUI / CLI] <---> [X25519 Keypair] <---> [Stream Engine (64 KB Chunk)] |\n"
        "+-------------------------------------------------------------------------+\n"
        "       |                                                    |\n"
        "   UDP Discovery                                     AES-256-GCM TCP Frame\n"
        "   (Port 5051)                                       (Port 5050)\n"
        "       |                                                    |\n"
        "       v                                                    v\n"
        "+-------------------------------------------------------------------------+\n"
        "|                              SERVER (v4.5)                              |\n"
        "|  • Non-blocking Multiplexed Dispatcher                                  |\n"
        "|  • Public Key Directory (X25519 Registry)                               |\n"
        "|  • Channel Router (#general, #dev, #random)                             |\n"
        "|  • SQLite Audit Database (lan_chat.db)                                  |\n"
        "|  • Heartbeat Watchdog & Pruner (15s ping / 60s timeout)                 |\n"
        "+-------------------------------------------------------------------------+\n"
        "                                                            ^\n"
        "                                                     AES-256-GCM TCP Frame\n"
        "                                                     [E2EE Private Payload]\n"
        "                                                            |\n"
        "+-------------------------------------------------------------------------+\n"
        "|                                 CLIENT B                                |\n"
        "|  [GUI / CLI] <---> [Shared ECDH Key] <---> [Direct-to-Disk Downloader]  |\n"
        "+-------------------------------------------------------------------------+"
    )
    add_p(doc, "Figure 2.1: Proposed architecture, component interaction, and network topology.", italic=True)
    
    add_heading_styled(doc, "2.2 Tools and System Requirements", level=2)
    tbl_tools = doc.add_table(rows=1, cols=3)
    t_headers = ["Tool / Resource", "Version / Specification", "Purpose"]
    t_rows = [
        ["Python", "3.8 or later (3.12 verified)", "Core runtime for server and dual clients."],
        ["cryptography", ">= 41.0.0 (hazmat primitives)", "AES-GCM, X25519, HKDF, PBKDF2 implementations."],
        ["Standard Library", "socket, threading, sqlite3, tkinter, hashlib, ctypes, winsound", "Networking, concurrency, persistence, GUI, hashing, native audio."],
        ["SQLite 3", "Bundled with Python (lan_chat.db)", "Persistent message history and file transfer audit logs."],
        ["Operating System", "Windows 10 / 11", "Native host OS; WinMM MCI support for voice notes."],
        ["Network Infrastructure", "Single IP Subnet (Ethernet / Wi-Fi)", "Broadcast UDP discovery and reliable TCP transport."],
        ["Wireshark", "Version 4.0 or later", "Packet analysis on filters udp.port==5051 and tcp.port==5050."]
    ]
    format_table(tbl_tools, [1.4, 2.3, 2.7], t_headers, t_rows)
    
    add_heading_styled(doc, "2.3 Addressing and Protocol Selection", level=2)
    tbl_endpoints = doc.add_table(rows=1, cols=4)
    ep_headers = ["Endpoint / Entity", "Interface / Port", "Transport", "Operational Role"]
    ep_rows = [
        ["Server TCP Listener", "0.0.0.0 : 5050", "TCP", "Accepts encrypted client sessions; multiplexes packets."],
        ["Server UDP Responder", "0.0.0.0 : 5051", "UDP", "Listens for discovery broadcasts; returns server TCP port."],
        ["Client Discovery", "255.255.255.255 : 5051", "UDP Broadcast", "Emits LANCHAT_DISCOVER to locate local servers."],
        ["Client TCP Session", "DHCP Assigned / Ephemeral", "TCP", "Full-duplex stream carrying AES-GCM encrypted frames."]
    ]
    format_table(tbl_endpoints, [1.5, 1.6, 1.0, 2.3], ep_headers, ep_rows)
    
    doc.add_page_break()
    
    add_heading_styled(doc, "2.4 Cryptographic Design & E2EE Mechanics", level=2)
    add_p(doc,
        "The architecture enforces a nested, dual-layer cryptographic design providing both network-wide confidentiality and "
        "pairwise zero-knowledge secrecy."
    )
    tbl_crypto = doc.add_table(rows=1, cols=3)
    c_headers = ["Cryptographic Primitive", "Algorithm / Standard", "Operational Parameters & Security Function"]
    c_rows = [
        ["Transport Encryption", "AES-256-GCM (NIST SP 800-38D)", "256-bit key, 12-byte unique nonce per frame, 16-byte integrity tag."],
        ["Cluster Passphrase KDF", "PBKDF2-HMAC-SHA256 (RFC 8018)", "200,000 iterations, 32-byte key, fixed cluster salt."],
        ["Asymmetric Key Exchange", "X25519 ECDH (RFC 7748)", "Curve25519 ephemeral keypair per client session; raw 32-byte pubkeys."],
        ["Session Key Derivation", "HKDF-SHA256 (RFC 5869)", "Salt = lan-chat-e2ee-salt-v2, Info = lan-chat-e2ee-session-key, 32 bytes."],
        ["File & Chunk Integrity", "SHA-256 (FIPS 180-4)", "Streaming 64 KB block digest computation; verified on disk write."],
        ["Random Nonce Source", "OS CSPRNG (os.urandom)", "Cryptographically secure 12-byte random nonces generated per frame."]
    ]
    format_table(tbl_crypto, [1.5, 2.0, 2.9], c_headers, c_rows)
    
    add_p(doc, "Mathematical Formulation of X25519 Key Agreement:", bold_prefix="Key Exchange Mechanics: ")
    add_p(doc,
        "Let Alice generate ephemeral private scalar a and public curve point A = a · G. Let Bob generate private scalar b "
        "and public point B = b · G. Via Diffie-Hellman commutativity:\n"
        "S_Alice = a · B = a · (b · G) = b · (a · G) = S_Bob = S\n\n"
        "Both parties arrive at identical 32-byte raw shared secret S without transmitting secret exponents. The symmetric "
        "session key is derived through HKDF-Extract and HKDF-Expand:\n"
        "K_session = HKDF_Expand(HKDF_Extract(salt_e2ee, S), \"lan-chat-e2ee-session-key\", 32)\n\n"
        "Nested Wire Frame Layout:\n"
        "1. Inner Payload (E2EE): Ciphertext_e2ee = AES_GCM_Encrypt(K_session, nonce_e2ee, Message_Plaintext)\n"
        "2. Outer Frame (Transport): Frame = Length(4B) || Nonce_trans(12B) || AES_GCM_Encrypt(K_trans, Nonce_trans, JSON_Payload)"
    )
    
    doc.add_page_break()
    
    add_heading_styled(doc, "3 Implementation and Technical Working", level=1)
    add_heading_styled(doc, "3.1 Methodology & Development Stages", level=2)
    add_bullet(doc, "Designed key derivation (PBKDF2), ephemeral X25519 keypairs, HKDF-SHA256, length-prefixed framing, and streaming SHA-256.", bold_prefix="Stage 1 - Cryptographic Engine: ")
    add_bullet(doc, "Implemented non-blocking TCP socket server, UDP discovery responder, room dispatching, and SQLite schema persistence.", bold_prefix="Stage 2 - Server Relay Architecture: ")
    add_bullet(doc, "Created desktop GUI using Tkinter dark theme and terminal client with ANSI non-blocking console display.", bold_prefix="Stage 3 - Dual Client Interfaces: ")
    add_bullet(doc, "Developed disk-to-disk 64 KB chunking, streaming SHA-256 hashing, and end-of-transfer integrity checks.", bold_prefix="Stage 4 - Multiplexed File Engine: ")
    add_bullet(doc, "Integrated native WinMM audio recording, unread badges, typing indicators, and transfer audit history.", bold_prefix="Stage 5 - Media & Interaction Polish: ")
    add_bullet(doc, "Subjected implementation to Wireshark traffic inspection, memory profiling, and adversarial packet injection.", bold_prefix="Stage 6 - Rigorous Verification: ")
    
    add_heading_styled(doc, "3.2 Module Breakdown & Implementation Details", level=2)
    tbl_modules = doc.add_table(rows=1, cols=3)
    m_headers = ["Module File", "Key Functions / Classes", "Technical Responsibilities"]
    m_rows = [
        ["crypto_utils.py", "derive_transport_key(), generate_ecdh_keypair(), derive_e2ee_shared_key(), send_encrypted_frame(), recv_encrypted_frame(), sanitize_filename(), compute_file_sha256(), start_voice_recording()", "Cryptographic primitives, framing, streaming integrity, audio capture, and path sanitization."],
        ["server.py", "init_database(), handle_client(), udp_discovery_responder(), heartbeat_watchdog(), broadcast_to_room()", "Multi-threaded TCP listener, UDP discovery server, public key directory, room routing, and SQLite persistence."],
        ["gui_client.py", "LanChatGUI, _do_auto_discover(), _send_message(), _handle_file_chunk(), _on_receive_dm(), _show_transfer_history()", "Tkinter desktop interface, segregated room tabs, unread message badges, inline voice notes, and file progress."],
        ["client.py", "CLIClient, _receive_loop(), _handle_command(), print_prompt(), send_file_stream()", "Asynchronous CLI interface, ANSI cursor management, live transfer progress meters, and slash-command parser."]
    ]
    format_table(tbl_modules, [1.5, 2.5, 2.4], m_headers, m_rows)
    
    add_p(doc, "Core Length-Prefixed Transport Framing Pseudocode:", bold_prefix="Framing Implementation: ")
    add_code_block(doc,
        "# Sending an authenticated transport frame\n"
        "nonce = os.urandom(12)\n"
        "ciphertext = AESGCM(K_transport).encrypt(nonce, json_bytes, None)\n"
        "payload = nonce + ciphertext\n"
        "conn.sendall(len(payload).to_bytes(4, byteorder='big') + payload)\n\n"
        "# Receiving and authenticating frame\n"
        "raw_len = read_exactly(conn, 4)\n"
        "frame_len = int.from_bytes(raw_len, byteorder='big')\n"
        "if frame_len > 50 * 1024 * 1024: raise SecurityException('Frame exceeds 50MB')\n"
        "raw_frame = read_exactly(conn, frame_len)\n"
        "plaintext = AESGCM(K_transport).decrypt(raw_frame[:12], raw_frame[12:], None)"
    )
    
    doc.add_page_break()
    
    add_heading_styled(doc, "3.3 Protocol Mechanics and Packet Structures", level=2)
    tbl_packets = doc.add_table(rows=1, cols=3)
    p_headers = ["Packet Type", "Direction", "Schema & Key Attributes"]
    p_rows = [
        ["JOIN / JOIN_OK", "Client ↔ Server", "Handshake: {type: 'JOIN', username: 'Alice', pubkey: '3fa9b4...hex'}. Reply returns room list."],
        ["USERLIST", "Server → Clients", "Directory sync: {type: 'USERLIST', users: [{username, pubkey, status}, ...]}"],
        ["ROOM_MSG", "Client ↔ Server", "Broadcast chat: {type: 'ROOM_MSG', room: '#general', sender: 'Alice', content: '...', timestamp: '...'}"],
        ["PMSG", "Client → Server → Target", "E2EE Direct Message: {type: 'PMSG', sender: 'Alice', target: 'Bob', content: 'base64(nonce+ct)'}"],
        ["FILE_START / PFILE_START", "Sender → Server → Target", "Transfer metadata: {transfer_id, filename, filesize, filehash, num_chunks, is_e2ee}"],
        ["FILE_CHUNK", "Sender → Server → Target", "Data block: {transfer_id, chunk_idx, total_chunks, data: 'base64(64KB)'}"],
        ["FILE_END", "Sender → Server → Target", "Completion trigger: {transfer_id}; triggers SHA-256 verification and file close."],
        ["STATUS / TYPING", "Client → Server → Room", "Presence and typing status: {type: 'TYPING', sender: 'Alice', is_typing: true}"],
        ["PING / PONG", "Server ↔ Client", "Keepalive heartbeat occurring every 15 seconds; prunes dead sockets after 60s."]
    ]
    format_table(tbl_packets, [1.6, 1.4, 3.4], p_headers, p_rows)
    
    add_p(doc, "Sequence Flow of Secure File Transfer:", bold_prefix="File Streaming Pipeline: ")
    add_p(doc,
        "1. Pre-calculation: Sender reads file in 64 KB blocks, hashes via hashlib.sha256(), and computes total chunk count.\n"
        "2. Announcement: Sender transmits PFILE_START with filename, size, hash, and chunk count.\n"
        "3. Chunk Streaming: Sender reads 64 KB from disk, encrypts under E2EE session key (if private), encodes in Base64, and transmits inside FILE_CHUNK.\n"
        "4. Disk-to-Disk Writing: Receiver decodes payload, decrypts chunk, writes directly to target file in downloads/, and feeds chunk into running SHA-256 hasher.\n"
        "5. Final Verification: Upon receiving FILE_END, receiver finalizes digest. If hash matches expected, file is verified; otherwise, deleted immediately."
    )
    
    add_heading_styled(doc, "3.4 Execution Procedure & Deployment", level=2)
    add_p(doc, "Prerequisites: Python 3.8+ and cryptography>=41.0.0 installed on all workstations within the local subnet.")
    add_code_block(doc,
        "# Step 1: Install dependencies\n"
        "pip install -r requirements.txt\n\n"
        "# Step 2: Launch central relay server\n"
        "python server.py\n\n"
        "# Step 3: Launch Graphical Desktop Client (Workstations)\n"
        "python gui_client.py\n\n"
        "# Step 4: Alternative Asynchronous CLI Client\n"
        "python client.py"
    )
    
    doc.add_page_break()
    
    add_heading_styled(doc, "4 Testing and Results", level=1)
    add_heading_styled(doc, "4.1 Test Plan and Validation Matrix", level=2)
    tbl_tests = doc.add_table(rows=1, cols=5)
    t_hdrs = ["Test ID", "Test Scope & Inputs", "Expected Result", "Observed Result", "Status"]
    t_data = [
        ["T1", "UDP Broadcast Auto-Discovery (Port 5051)", "Client locates server without manual IP entry.", "Broadcast token LANCHAT_DISCOVER answered with TCP 5050; instant handshake.", "Pass"],
        ["T2", "TCP Transport Encryption (Port 5050)", "High-entropy frames; zero plaintext visible on wire.", "Wireshark packet stream verified 100% opaque payloads; no usernames or text leaked.", "Pass"],
        ["T3", "Zero-Knowledge E2EE Storage Isolation", "Server database stores solely opaque ciphertext for DMs.", "Querying SELECT * FROM messages WHERE is_private=1 shows only [E2EE Private Message].", "Pass"],
        ["T4", "SHA-256 Integrity & Corruption Check", "Receiver aborts and rejects tampered files.", "Single-bit injected chunk triggered immediate [Hash Mismatch / Corrupted] rejection.", "Pass"],
        ["T5", "Memory Consumption During Large File (2GB)", "Process RAM stays flat (<30 MB).", "Memory profiler confirmed 18-24 MB flatline usage during entire 2GB transfer.", "Pass"],
        ["T6", "Directory Traversal File Name Injection", "Sanitize path; reject ../ traversal characters.", "Input ../../windows/system32/evil.exe stripped to evil.exe inside downloads/.", "Pass"],
        ["T7", "Multi-Channel Tab & DM Notification", "Segregated tab histories; cross-room DM popups.", "Received DM triggered visual alert badge and one-click quick switch banner.", "Pass"]
    ]
    format_table(tbl_tests, [0.7, 1.4, 1.4, 2.2, 0.7], t_hdrs, t_data)
    
    add_heading_styled(doc, "4.2 Results and Execution Evidence", level=2)
    add_bullet(doc, "Discovery was captured on UDP 5051 showing LANCHAT_DISCOVER followed by unicast reply LANCHAT_SERVER:5050:SecureServer, validating zero-configuration connection.", bold_prefix="T1 Discovery Capture: ")
    add_bullet(doc, "Analysis of TCP port 5050 streams in Wireshark showed all packet payloads consisted of uniform random byte distributions with Shannon entropy > 7.98, confirming AES-256-GCM transport opacity.", bold_prefix="T2 On-Wire Encryption: ")
    add_bullet(doc, "Inspecting lan_chat.db on the server host verified that private messages, private files, and voice notes contain zero plaintext, confirming true zero-knowledge relay behavior.", bold_prefix="T3 Zero-Knowledge Relay: ")
    add_bullet(doc, "Tests T4 and T5 confirmed strict end-to-end integrity. Corrupted chunks were flagged immediately, while memory footprint remained flat (< 30 MB) during multi-gigabyte transfers.", bold_prefix="T4 & T5 Streaming Integrity & RAM: ")
    add_bullet(doc, "Test T6 proved that sanitize_filename() effectively neutralizes relative and absolute directory traversal vectors, strictly isolating downloads to designated folders.", bold_prefix="T6 Path Sanitization: ")
    add_bullet(doc, "Test T7 confirmed that room histories remain isolated while unread badges and notification banners ensure incoming direct messages are never missed.", bold_prefix="T7 User Experience & Notifications: ")
    
    add_heading_styled(doc, "4.3 Objective Achievement Matrix", level=2)
    tbl_achieve = doc.add_table(rows=1, cols=3)
    ach_hdrs = ["Objective ID", "Associated Test Case", "Achievement Status & Evidence Summary"]
    ach_data = [
        ["O1", "T1", "Achieved: Complete cloud independence; zero-configuration UDP discovery."],
        ["O2", "T2", "Achieved: AES-256-GCM transport layer verified via Wireshark capture."],
        ["O3", "T3", "Achieved: X25519/HKDF zero-knowledge E2EE confirmed via SQLite audit inspection."],
        ["O4", "T4, T5", "Achieved: 64 KB chunked streaming pipeline with streaming SHA-256 and <30 MB RAM."],
        ["O5", "T6", "Achieved: Path sanitization verified; directory traversal attempts neutralized."],
        ["O6", "T7", "Achieved: Multi-channel isolated chat, live presence, typing alerts, and voice notes."]
    ]
    format_table(tbl_achieve, [1.2, 1.4, 3.8], ach_hdrs, ach_data)
    
    doc.add_page_break()
    
    add_heading_styled(doc, "5 Discussion and Conclusion", level=1)
    add_heading_styled(doc, "5.1 Discussion and Comparative Analysis", level=2)
    tbl_comp = doc.add_table(rows=1, cols=4)
    c_headers = ["Evaluation Criterion", "This Project (LAN Suite v4.5)", "Cloud Tools (Slack / Teams)", "Basic Socket Chat"]
    c_rows = [
        ["Internet Connection", "Not Required (Air-Gapped)", "Mandatory WAN Access", "Not Required"],
        ["Server Auto-Discovery", "Automatic UDP Broadcast", "Centralized DNS / Cloud", "Manual IP Configuration"],
        ["On-Wire Wire Protection", "AES-256-GCM on Every Frame", "TLS to Cloud Provider", "Plaintext (None)"],
        ["Relay Decryption Ability", "Zero-Knowledge (Ciphertext only)", "Full Plaintext Access", "Full Plaintext Access"],
        ["Transfer Memory Profile", "64 KB Bounded Streaming", "Managed by Cloud CDN", "Whole-File RAM Buffering"],
        ["Integrity Verification", "GCM Tag + SHA-256 Stream", "Cloud Service Managed", "None"]
    ]
    format_table(tbl_comp, [1.6, 1.8, 1.6, 1.4], c_headers, c_rows)
    
    add_heading_styled(doc, "5.2 Advantages and Practical Applications", level=2)
    add_bullet(doc, "Absolute operational autonomy during ISP blackouts or within secured air-gapped laboratory networks.", bold_prefix="Air-Gapped Reliability: ")
    add_bullet(doc, "Zero-knowledge design ensures that even a compromised server machine cannot expose private conversations.", bold_prefix="Guaranteed Privacy: ")
    add_bullet(doc, "Predictable, minimal memory overhead allows concurrent multi-gigabyte transfers on low-resource hardware.", bold_prefix="Resource Efficiency: ")
    add_bullet(doc, "University research labs, enterprise confidential floors, examination rooms, and mobile tactical units.", bold_prefix="Primary Applications: ")
    
    add_heading_styled(doc, "5.3 Limitations", level=2)
    add_bullet(doc, "The transport key uses a fixed application salt with a shared passphrase; out-of-band passphrase compromise exposes the outer transport layer (though inner E2EE remains secure).", bold_prefix="Fixed Salt & Passphrase Scope: ")
    add_bullet(doc, "Public keys are relayed without out-of-band fingerprint verification, allowing a theoretical active MITM server to swap public keys.", bold_prefix="Key Fingerprint Verification: ")
    add_bullet(doc, "Multi-user rooms rely on transport layer protection; group-level E2EE (e.g. MLS) is not implemented.", bold_prefix="Room Broadcast Scope: ")
    add_bullet(doc, "Voice recording leverages native Windows WinMM multimedia APIs; cross-platform Linux/macOS audio requires additional drivers.", bold_prefix="Platform-Specific Audio: ")
    
    add_heading_styled(doc, "5.4 Challenges and Solutions", level=2)
    tbl_chal = doc.add_table(rows=1, cols=3)
    ch_headers = ["Engineering Challenge", "Underlying Cause / Diagnosis", "Engineered Solution & Verification"]
    ch_rows = [
        ["Packet Concatenation & Splitting", "TCP is a continuous byte stream without packet boundaries.", "Length-prefixed 4-byte big-endian framing with read_exactly() loop and 50MB sanity check."],
        ["Tkinter GUI Freezing / Deadlocks", "Worker threads directly updating UI controls.", "All network event callbacks marshalled to GUI thread via root.after(0, callback)."],
        ["Terminal Input Overwriting", "Asynchronous messages clobbering interactive CLI input line.", "ANSI cursor escape codes (\\r\\033[K) coupled with a threading.Lock console mutex."],
        ["Audio Recording without Binaries", "Restricted project environment forbidding third-party C binaries.", "Interfaced directly with Windows winmm.dll via ctypes (16 kHz, 16-bit mono WAV)."],
        ["Directory Traversal Vulnerability", "Attacker submitting malicious ../ filenames in file transfer.", "Engineered sanitize_filename() stripping separators and parent directory tokens."]
    ]
    format_table(tbl_chal, [1.6, 2.0, 2.8], ch_headers, ch_rows)
    
    add_heading_styled(doc, "5.5 Future Scope", level=2)
    add_bullet(doc, "Implementation of Messaging Layer Security (MLS) or Signal-style Double Ratchet for encrypted group channels.", bold_prefix="Group-Level E2EE: ")
    add_bullet(doc, "Generation and out-of-band verification of cryptographic safety numbers / QR codes.", bold_prefix="Safety Numbers & Fingerprints: ")
    add_bullet(doc, "Incorporation of monotonic frame sequence numbers to formally prevent replay attacks.", bold_prefix="Replay Protection: ")
    add_bullet(doc, "Cross-platform audio support using PortAudio / ALSA and real-time audio/video calling via WebRTC.", bold_prefix="Cross-Platform Voice & Video: ")
    
    add_heading_styled(doc, "5.6 Conclusion", level=2)
    add_p(doc,
        "The Secure LAN Chat and Multiplexed File Transfer Suite demonstrates that enterprise-grade cryptographic security, "
        "robust file multiplexing, and zero-configuration networking can be achieved using native Python socket programming without "
        "any reliance on external cloud services. Through dual-layer AES-256-GCM and X25519 ECDH encryption, the system guarantees "
        "zero-knowledge privacy for private communications while preserving lightweight, predictable system performance. "
        "All six project objectives (O1 through O6) have been rigorously tested and achieved."
    )
    
    doc.add_page_break()
    
    add_heading_styled(doc, "References", level=1)
    refs = [
        "[1] J. Postel, “User Datagram Protocol,” RFC 768, Internet Engineering Task Force (IETF), Aug. 1980.",
        "[2] W. M. Eddy, Ed., “Transmission Control Protocol (TCP),” RFC 9293, IETF, Aug. 2022.",
        "[3] M. Dworkin, “Recommendation for Block Cipher Modes of Operation: Galois/Counter Mode (GCM) and GMAC,” NIST Special Publication 800-38D, Nov. 2007.",
        "[4] D. J. Bernstein, “Curve25519: New Diffie-Hellman speed records,” in Public Key Cryptography – PKC 2006, LNCS vol. 3958. Berlin: Springer, 2006, pp. 207–228.",
        "[5] A. Langley, M. Hamburg, and S. Turner, “Elliptic Curves for Security,” RFC 7748, IETF, Jan. 2016.",
        "[6] H. Krawczyk and P. Eronen, “HMAC-based Extract-and-Expand Key Derivation Function (HKDF),” RFC 5869, IETF, May 2010.",
        "[7] K. Moriarty, B. Kaliski, and A. Rusch, “PKCS #5: Password-Based Cryptography Specification Version 2.1,” RFC 8018, IETF, Jan. 2017.",
        "[8] National Institute of Standards and Technology, “Secure Hash Standard (SHS),” FIPS PUB 180-4, Aug. 2015.",
        "[9] Python Cryptographic Authority, “cryptography: Cryptographic Recipes and Primitives,” https://cryptography.io/.",
        "[10] Python Software Foundation, “socket — Low-level networking interface,” Python Standard Library Documentation, https://docs.python.org/3/library/socket.html.",
        "[11] Wireshark Foundation, “Wireshark User’s Guide,” https://www.wireshark.org/docs/wsug_html_chunked/."
    ]
    for rf in refs:
        add_p(doc, rf, space_after=3)
        
    add_heading_styled(doc, "AI Usage Declaration", level=1)
    add_p(doc,
        "AI Tool Employed: Antigravity / Claude (Anthropic).\n"
        "Nature of Assistance: Drafting, formatting, and structural refinement of technical report documentation from the project "
        "codebase and experimental test records. The AI did not execute network tests or synthesize experimental observations; all "
        "verification outcomes and empirical data were gathered directly on the local testbed.\n\n"
        "Declaration: We take full collective responsibility for the technical accuracy and integrity of this report and the underlying implementation."
    )
    
    tbl_ai_sig = doc.add_table(rows=1, cols=3)
    format_table(tbl_ai_sig, [1.0, 3.2, 2.2], ["Sr. No.", "Student Name", "PRN / Signature"], [
        ["1", "Anurag Ranjan", "1262243134  [Signed]"],
        ["2", "Prateek Verma", "1262243059  [Signed]"],
        ["3", "Priyanshu Singh", "1262243106  [Signed]"],
        ["4", "Vinay Srinivasa", "1262243121  [Signed]"]
    ])
    
    doc.add_page_break()
    
    add_heading_styled(doc, "Appendices", level=1)
    add_heading_styled(doc, "Appendix A: Code and Configuration Layout", level=2)
    add_p(doc, "Project repository organization and core file mapping:")
    add_code_block(doc,
        "Secure-LAN-Chat-and-File-Transfer/\n"
        "├── crypto_utils.py     # AES-GCM, X25519, HKDF, PBKDF2, streaming SHA-256, WinMM audio\n"
        "├── server.py           # Multi-threaded TCP relay, UDP discovery responder, SQLite database\n"
        "├── gui_client.py       # Tkinter desktop GUI, room tabs, unread badges, voice notes, progress\n"
        "├── client.py           # Asynchronous CLI client, ANSI console refresh, live progress bar\n"
        "├── lan_chat.db         # Persistent SQLite database storing room messages & audit logs\n"
        "└── requirements.txt    # cryptography>=41.0.0"
    )
    
    add_heading_styled(doc, "Appendix B: Representative Wire Packet Schemas", level=2)
    add_code_block(doc,
        "// 1. Handshake Packet (Client -> Server)\n"
        "{\n"
        "  \"type\": \"JOIN\",\n"
        "  \"username\": \"Anurag\",\n"
        "  \"pubkey\": \"3fa9b4c0e68d1217e94582f3...hex\"\n"
        "}\n\n"
        "// 2. Broadcast Room Message (Client -> Server -> Room Members)\n"
        "{\n"
        "  \"type\": \"ROOM_MSG\",\n"
        "  \"room\": \"#general\",\n"
        "  \"sender\": \"Anurag\",\n"
        "  \"content\": \"System deployed and verified on LAN.\",\n"
        "  \"timestamp\": \"14:23:05\"\n"
        "}\n\n"
        "// 3. Zero-Knowledge E2EE Private Message (Client -> Server -> Recipient)\n"
        "{\n"
        "  \"type\": \"PMSG\",\n"
        "  \"sender\": \"Anurag\",\n"
        "  \"target\": \"Prateek\",\n"
        "  \"content\": \"base64(12B_nonce + e2ee_aes_gcm_ciphertext)\",\n"
        "  \"sender_pubkey\": \"3fa9b4c0...hex\",\n"
        "  \"timestamp\": \"14:23:10\"\n"
        "}\n\n"
        "// 4. Multiplexed Streaming File Metadata (Sender -> Server -> Recipient)\n"
        "{\n"
        "  \"type\": \"PFILE_START\",\n"
        "  \"transfer_id\": \"a1b2c3d4\",\n"
        "  \"filename\": \"network_benchmark.pcap\",\n"
        "  \"filesize\": 15482900,\n"
        "  \"filehash\": \"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855\",\n"
        "  \"num_chunks\": 237,\n"
        "  \"target\": \"Prateek\",\n"
        "  \"is_e2ee\": true,\n"
        "  \"is_voice\": false\n"
        "}\n\n"
        "// 5. Streaming File Chunk (64 KB Encrypted Block)\n"
        "{\n"
        "  \"type\": \"FILE_CHUNK\",\n"
        "  \"transfer_id\": \"a1b2c3d4\",\n"
        "  \"chunk_idx\": 42,\n"
        "  \"total_chunks\": 237,\n"
        "  \"data\": \"base64(64KB_chunk_payload)\",\n"
        "  \"target\": \"Prateek\"\n"
        "}"
    )
    
    add_heading_styled(doc, "Appendix C: Individual Contributions", level=2)
    tbl_contrib = doc.add_table(rows=1, cols=3)
    c_hdrs = ["Student Name & PRN", "Core Technical Responsibilities Completed", "Key Deliverables & Evidence"]
    c_rows = [
        ["Anurag Ranjan\n(1262243134)", "Cryptographic architecture design (PBKDF2, X25519 ECDH, HKDF, AES-256-GCM); streaming 64 KB file engine with SHA-256 integrity validation; WinMM audio recording.", "crypto_utils.py, streaming pipeline, directory traversal sanitization."],
        ["Prateek Verma\n(1262243059)", "Server relay core engineering; multi-threaded TCP connection multiplexing; UDP discovery responder; SQLite database schema and audit logging; heartbeat watchdog.", "server.py, lan_chat.db persistence, UDP broadcast discovery service."],
        ["Priyanshu Singh\n(1262243106)", "Tkinter desktop GUI design; multi-channel tab management; unread message counters; incoming DM alert banner with quick-switch; inline audio player.", "gui_client.py, GUI styling, asynchronous thread marshalling."],
        ["Vinay Srinivasa\n(1262243121)", "Asynchronous CLI client development; ANSI non-blocking screen rendering; network traffic analysis with Wireshark; test plan execution and report preparation.", "client.py, Wireshark captures (T1-T7), empirical results validation."]
    ]
    format_table(tbl_contrib, [1.6, 2.7, 2.1], c_hdrs, c_rows)
    
    output_docx = "Secure_LAN_Chat_and_File_Transfer_Report.docx"
    output_pdf = "Secure_LAN_Chat_and_File_Transfer_Report.pdf"
    
    doc.save(output_docx)
    print(f"Successfully generated DOCX: {output_docx}")
    
    try:
        docx2pdf.convert(output_docx, output_pdf)
        print(f"Successfully converted to PDF: {output_pdf}")
    except Exception as e:
        print(f"PDF conversion failed: {e}")

if __name__ == "__main__":
    build_report()
