# OQ-020 — Latency Methodology & Infrastructure Cost Assessment

**Date:** 2026-12-04  
**Status:** Planning & Estimation Only *(Zero AWS resources provisioned)*

---

## 1. Bangladesh Network Latency Test Methodology

To empirically measure real user latency from Bangladesh (`DAC` / Dhaka ISP paths) to `ap-southeast-1` (Singapore) and `ap-south-1` (Mumbai) prior to Phase 8:
1. Measure HTTPS RTT (`curl -w "%{time_namelookup},%{time_connect},%{time_appconnect},%{time_starttransfer}\n"`) from 3+ major Bangladesh ISP networks (e.g., BDIX/tier-1 fiber, mobile 4G) to AWS regional endpoints in `ap-southeast-1` and `ap-south-1`.
2. Measure end-to-end BFF `/api/v1/health` and `/api/v1/dashboard/summary` p50/p95 latency during peak business hours (10:00–17:00 BST).
3. Verify TLS 1.2+/1.3 session resumption and CloudFront/CDN edge caching for static Next.js assets (never caching `/api/*` `Cache-Control: no-store`).

## 2. Estimated Monthly Infrastructure Cost (Unprovisioned Planning Estimate)

> [!NOTE]
> Estimates below are planning ranges based on standard AWS public on-demand pricing; exact billing depends on final instance sizing and reserved/savings commitments.

| Component | Primary (`ap-southeast-1`) | DR (`ap-south-1`) | Est. Monthly Range (USD) |
|---|---|---|---:|
| Compute (BFF + Tryton + Next.js, Multi-AZ) | 2x–4x vCPU/8–16GB nodes | Pilot-light / on-demand DR | \$180 – \$420 |
| PostgreSQL 18.6 + PgBouncer + EBS gp3 | Primary DB + Multi-AZ replica | S3 CRR WAL/Base backups (or warm standby) | \$160 – \$380 |
| AWS Secrets Manager + KMS CMK | Regional secrets + 1 CMK | Replicated secrets + 1 DR CMK | \$10 – \$35 |
| S3 Backup + CRR + Data Transfer | Daily `pg_basebackup` + WAL | Replicated archive | \$20 – \$75 |
| Route 53 + CloudWatch + ALB | Load balancer + health checks | Standby DNS/monitoring | \$45 – \$90 |
| **Estimated Total** | | | **\$415 – \$1,000 / mo** |
