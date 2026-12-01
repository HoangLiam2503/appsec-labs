# Phishing Email Analysis Report

**Home Lab 3 — Analyze Phishing Emails**
**Analyst:** Liam ([@HoangLiam2503](https://github.com/HoangLiam2503))
**Analysis date:** November 30 – December 1, 2026
**Samples:** 2 real-world phishing emails (`.eml`) from [rf-peixoto/phishing_pot](https://github.com/rf-peixoto/phishing_pot) (honeypot-collected, recipient anonymized as `phishing@pot`)

> ⚠️ All URLs, domains, and IPs below are **defanged** (`hxxps`, `[.]`). Do not visit them.

---

## Executive Summary

I analyzed two phishing emails with header analysis, IP reputation checks, body decoding, and URL inspection. **Both are malicious**, and they show two levels of sophistication:

| # | Lure | Impersonates | Technique | Verdict |
|---|---|---|---|---|
| 1 | "World Cup 2026" prize of R$ 100,000 | Visa | Unauthenticated mail from a rented VPS; tracked link on Google Cloud Run | **Malicious, High confidence** |
| 2 | "4.7/5 rated" OKX Web3 wallet extension | OKX | Relayed through a likely compromised corporate mail server; Cyrillic homoglyph extension on the Chrome Web Store | **Malicious, High confidence** |

**Key takeaway:** Both attackers hosted their payloads on **trusted platforms** (Google Cloud Run and Chrome Web Store), so URL reputation tools (VirusTotal, urlscan.io) were largely inconclusive. The verdicts rest on **header forensics and manual content analysis**.

---

## Methodology

| Step | What I checked | Tools |
|---|---|---|
| 1. Header extraction | `From` / `Return-Path` / `Reply-To` alignment, `Received` chain (bottom-up), SPF/DKIM/DMARC, `Message-ID`, `X-Mailer` | `grep`, `sed` |
| 2. Header visualization | Relay hops, authentication results | MXToolbox Email Header Analyzer |
| 3. IP reputation | Blacklists, ISP/ASN, hosting type, geolocation | MXToolbox Blacklist, AbuseIPDB |
| 4. Body decoding | Base64 / quoted-printable / MIME parts, encoded-word headers | Python `email` module ([`decode_eml.py`](decode_eml.py)), `base64 -d` |
| 5. URL analysis | Displayed text vs. real `href`, hosting, tracking params, homoglyphs | `grep`, `urllib.parse.unquote`, urlscan.io, VirusTotal |
| 6. Content analysis | Impersonated brand, lure, urgency, target audience | Manual review |

Safety: all samples were opened only as text inside an isolated Kali VM. No links were clicked and no extensions were installed.

---

## Email #1: Visa "Copa 2026" Prize Lure

**Subject:** `Copa 2026: Oportunidade de prêmio no valor de R$ 100.000,00 — ID: 152092200`
**Received:** July 6, 2026

### Key Evidence

| # | Finding | Source |
|---|---|---|
| 1 | Sender domain `promocoes701035750` does not exist in DNS (no TLD); SPF, DKIM, and DMARC are all **none** | Header, MXToolbox |
| 2 | `Reply-To: suporte@notificacoes` differs from `From` | Header |
| 3 | Origin IP `95.179.194[.]86` is a **Vultr VPS** in London, UK (AS20473, `*.vultrusercontent[.]com`), not Visa infrastructure. The host claimed to be `127.0.0.1` in HELO | `Received` chain, AbuseIPDB |
| 4 | `X-Mailer: Custom Mailer v1.0`; no original `Message-ID` (Microsoft assigned one on receipt) | Header |
| 5 | Link hosted on **Google Cloud Run** with a per-victim `?cid=<victim email>` tracking parameter | Decoded body, urlscan.io |
| 6 | URL flagged as **Phishing** by LevelBlue (1/93) | VirusTotal |
| 7 | Brazil targeting: `lang="pt-BR"`, `R$ 100.000,00` currency format, Brazilian Portuguese spelling (`prêmio`) | Decoded body |

### Limitations
- The landing page returned **404** in every available scan (Oct–Dec 2026, all from the US). It was likely taken down, or it cloaks its content from non-Brazilian or scanner IPs. The final payload could not be determined.
- The IP has 0 AbuseIPDB reports and only an ASN-level UCEPROTECT L3 listing (weak evidence). The sample is ~5 months old, so current reputation may not reflect the IP's reputation at send time.

---

## Email #2: Fake "OKX Wallet" Chrome Extension

**Subject (Base64-decoded):** `<name> ⭐ 4.7/5 Rating: OKX Web3 Extension on Chrome Web Store`
**Received:** July 8, 2026

### Mail Flow (`Received` chain, read bottom-up)

```
sb8b3bcb5.fastvps-server[.]com (5.188.28[.]177)   ← true origin: rented VPS, Russia
        ↓
HPEX15.handpay.com[.]cn (internal Exchange 2013)   ← abused corporate mail server
        ↓
spam1/mail.handpay.com[.]cn (180.168.61[.]82)      ← legitimate outbound gateway
        ↓
Microsoft 365 → recipient inbox
```

### Key Evidence

| # | Finding | Source |
|---|---|---|
| 1 | **Display-name spoofing:** `OKX Extension` <`hpayMonitorPlatform@handpay.com[.]cn`>, a domain unrelated to OKX | Header (Base64-decoded) |
| 2 | SPF = none, DMARC = none; DKIM = **fail**, with a malformed `d=http://dev.roombird[.]ru/` | Header |
| 3 | True origin `5.188.28[.]177`, a FastVPS rental server in Saint Petersburg, Russia (AS200487) | `Received` chain, AbuseIPDB |
| 4 | Relayed through Handpay's **end-of-life Exchange 2013** and its legitimate gateway (`mail.handpay.com[.]cn`, China Telecom AS4812), which points to a likely compromised account or misconfigured relay. This gave the mail a clean sending reputation | `Received` chain, AbuseIPDB |
| 5 | Both clickable elements ("Free Available" and `btn-connect`) point to counterfeit extension `inophbikolocpigmkhllfkdkiccjpggh`, named **`окх-wallet-dashboard`** with Cyrillic о, к, х, а, е (homoglyph attack) | Decoded body, `unquote()` |
| 6 | The **legitimate** OKX Wallet ID `mcohilncbfahbmgdjkbpemcciiolgcge` appears only in non-clickable code, likely as a decoy for automated scanners | Decoded body |
| 7 | `List-Unsubscribe` also points to the counterfeit extension, so the email client's "Unsubscribe" button leads to the lure | Header |
| 8 | The counterfeit extension has been **removed from the Chrome Web Store** | Manual verification (Dec 2026) |

### Limitations
- VirusTotal returned 0/93, and urlscan.io (EU vantage point) was redirected to Google's cookie-consent page and never reached the listing. This is expected for links on trusted platforms.
- The extension was removed before analysis, so its code and behavior (likely seed-phrase theft or a wallet drainer) could not be examined.
- The VPS location does not by itself attribute the attacker's identity or origin.

---

## Indicators of Compromise (IOCs)

| Email | Type | Value |
|---|---|---|
| #1 | IP | `95.179.194[.]86` |
| #1 | Sender | `nao-responder-Visa701035750@promocoes701035750` |
| #1 | Reply-To | `suporte@notificacoes` |
| #1 | URL | `hxxps://cop4asojateosom0-1094100152898[.]us-central1[.]run[.]app/?cid=<victim>` |
| #2 | IP (origin) | `5.188.28[.]177` |
| #2 | IP (abused relay) | `180.168.61[.]82` |
| #2 | Host | `sb8b3bcb5.fastvps-server[.]com` |
| #2 | Sender | `hpayMonitorPlatform@handpay.com[.]cn` |
| #2 | DKIM d= | `dev.roombird[.]ru` |
| #2 | Malicious extension ID | `inophbikolocpigmkhllfkdkiccjpggh` |
| #2 | URL | `hxxps://chromewebstore.google[.]com/detail/окх-wallet-dashboard/inophbikolocpigmkhllfkdkiccjpggh` |

---

## Recommendations

**For recipient organizations**
- Block the IPs, sender addresses, and URLs above at the email gateway.
- Reject or quarantine mail that fails DMARC or has a non-resolvable sender domain.
- Enforce a browser **extension allowlist** and block extension ID `inophbikolocpigmkhllfkdkiccjpggh`.
- Train users: verify the sender's actual address, not just the display name; be wary of prize or reward lures; install wallet extensions only through links on the vendor's official site.

**For the abused sender (Handpay)**
- Audit Exchange accounts for compromise and reset credentials.
- Restrict relaying to authenticated internal users only.
- Migrate off end-of-life Exchange 2013.
- Publish SPF, DKIM, and DMARC (`p=reject`) for `handpay.com.cn`.

---

## Lessons Learned

1. **Read the full `Received` chain.** In Email #2, `Authentication-Results` only showed the relay IP. The true origin was two hops lower.
2. **Don't trust HELO names.** Email #1's sender called itself `127.0.0.1`. The real IP was in parentheses.
3. **Reputation tools fail on trusted platforms.** Cloud Run and Chrome Web Store links scored clean or neutral. Manual analysis (homoglyphs, ID mismatch, header forgery) decided the verdicts.
4. **"Clean" ≠ safe.** 0% AbuseIPDB scores and 404 pages are typical of short-lived attacker infrastructure, especially for older samples.
5. **Decode before you grep.** Quoted-printable soft line breaks and Base64 bodies hide URLs from naive text searches.
6. **Observation ≠ attribution.** VPS geolocation shows where the attacker rented a server, not who they are.

---

## Tools Used

`grep` · `sed` · `base64` · Python (`email`, `urllib.parse`) · [MXToolbox](https://mxtoolbox.com) · [AbuseIPDB](https://www.abuseipdb.com) · [urlscan.io](https://urlscan.io) · [VirusTotal](https://www.virustotal.com) · Kali Linux VM
