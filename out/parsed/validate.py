import json, pandas as pd
g=json.load(open('out/ref/explorer_stats.json'))['G']
h=pd.read_parquet('out/parsed/header.parquet'); p=pd.read_parquet('out/parsed/paleo.parquet')
d=lambda s: pd.to_datetime(s,format='%m%d%Y',errors='coerce')
cnt=h.groupby('api12')['report_id'].transform('size')
key=h.api12+h.report_id
C=[("reports (header records)","reports",len(h)),
("rows (paleo records)","rows",len(p)),
("distinct_ages","distinct_ages",p.paleo_age.nunique()),
('placeholder age "- - - - -"',"placeholder",int((p.paleo_age=="- - - - -").sum())),
("eco_blank_rows","eco_blank_rows",int((p.ecozone=="").sum())),
("sidetrack_nonzero","sidetrack_nonzero",int((h.api12.str[-2:]!="00").sum())),
("lo_gt_md (low_sample>borehole_md)","lo_gt_md",int((h.low_sample>h.borehole_md).sum())),
("hi_gt_lo","hi_gt_lo",int((h.high_sample>h.low_sample).sum())),
("tot_mis (total_reports != reports per api)","tot_mis",int((h.total_reports!=cnt).sum())),
("rel_lt_eff (release<effective date)","rel_lt_eff",int((d(h.public_release_date)<d(h.paleo_effective_date)).sum())),
("ecoeq_blank","ecoeq_blank",int((h.ecozone_eq_mms=="").sum())),
("rem_blank","rem_blank",int((h.remark=="").sum())),
("lease_n (distinct non-blank)","lease_n",h.lease[h.lease!=""].nunique()),
("blocks_n (distinct non-blank)","blocks_n",h.block[h.block!=""].nunique()),
("api10 (distinct)","api10",h.api12.str[:10].nunique()),
("apis (distinct api12)","apis",h.api12.nunique()),
("dups (dup report keys)","dups",int(key.duplicated().sum())),
("paleo orphans vs header (not in ref)",None,int((~(p.api12+p.report_id).isin(key)).sum()))]
L=["| check | expected | actual | result |","|---|---|---|---|"]
for n,k,a in C:
    e=g[k] if k else 0
    L.append(f"| {n} | {e} | {a} | {'PASS' if e==a else 'FAIL'} |")
open('out/parsed/validation.md','w').write("# Validation vs out/ref/explorer_stats.json (G)\n\n"+"\n".join(L)+"\n")
print("\n".join(L))
