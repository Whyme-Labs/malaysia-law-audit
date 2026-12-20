# Act 758 s134: printed reference breaks across two editions

Inputs: [Bank Negara Malaysia’s 2013 publication](https://www.bnm.gov.my/media/uffnswgb/financial-services-act-2013.pdf), [AGC’s 2025 reprint](https://lom.agc.gov.my/ilims/upload/portal/akta/outputaktap/3252974_BI/ACT%20758%20%20AS%20AT%202025.pdf), and `acts/2013/758-financial-services/s-134.md` in `lexifina/malaysia-law` at `e2e0370cae38ddf8a944581bbabdbce4c56377a6`. The local replay requires `pdftotext`.

```sh
python3 scripts/replay_act758_s134_label_evidence.py --bnm BNM.pdf --agc AGC.pdf --corpus s-134.md
```

The actual subsection (6) starts on physical BNM p78 and AGC p139. On the following pages, subsection (7)’s references wrap before `(4)` in the BNM publication and before `(6)` in the AGC reprint. The exact corpus section preserves the latter line break. Swapped PDF roles and a single-byte alteration to any input are refused.

Source-layout evidence for #183 only. It does not establish which publication the corpus was extracted from, assess legal effect, or change the classification or coverage register.
