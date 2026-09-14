# Reference person: what `work = 80 W` means, and how the framework's person compares with the scales'

Sources: the pinned backend (biometeo 0.5.2 docstrings; the numerics are compiled
`.so` files, so definitions come from the documentation and the PET literature it
implements) and the scale papers (Lin & Matzarakis 2008; Tsai et al. 2026).

## 1. The framework's person (framework default)

| parameter | value | where fixed |
|---|---|---|
| clothing insulation `icl` | **0.5 clo** | `interfaces.ThermalInputs` default |
| `work` | **80 W** | same |
| height / weight | 1.75 m / 70 kg | same |
| age / sex / posture | 35 y / male / standing | same |
| mPET clothing model | `clo_auto=False` (icl used as given) | `adapters/biometeo_adapter.py` |

## 2. What `work = 80 W` is in biometeo

biometeo's docstring says only "work: activity of subject" (W). The definition is
inherited from the PET model it implements: Höppe (1999, *Int J Biometeorol* 43:71–75,
p. 73) defines PET's reference person by "work metabolism 80 W of light activity,
**added to basic metabolism**; heat resistance of clothing 0.9 clo". So `work` is the
**added (activity) metabolism above basal**, not total metabolic rate. For the framework's
1.75 m / 70 kg adult (DuBois area ≈ 1.85 m²), basal ≈ 45 W m⁻² × 1.85 ≈ 83 W, so total
≈ 163 W ≈ **88 W m⁻² ≈ 1.5 met**; the pythermalcomfort adapter maps this to 1.37 met
(its "light activity" convention, `adapters/pythermalcomfort_adapter.py`) — a stated,
bounded approximation, not an identity. biometeo's `mPET` additionally offers
`clo_auto=True` (adaptive clothing from Ta); the framework passes the declared icl.

## 3. The scales' reference persons

| scale | source | person underlying the index / scale | note |
|---|---|---|---|
| **PET** (index) | Höppe 1999 p. 73 | indoor reference: 0.9 clo, work 80 W (added to basal), 35 y male, 1.75 m, 75 kg (RayMan default) | the *comparison* room; outdoor conditions may use any clo/activity |
| **Lin & Matzarakis 2008** Taiwan PET classes | Lin 2008 IJB 52:281–290, p. 283 | thresholds fitted to 1,644 interviews (Lin et al. 2005); PET computed in RayMan **with each respondent's own activity and clothing** | no single reference clo/met behind the thresholds |
| **Tsai et al. 2026** Taiwan-Cwa mPET classes | Tsai 2026 IJB 70:240, methods + Table 4 | mPET in RayMan Pro **with questionnaire clothing (ISO 9920) and metabolic rate (ISO 8996)**; hot-season mean clothing **0.49 clo** (0.42–0.56), cool-season 0.70 clo | closest to the framework's 0.5 clo default |
| **Bröde et al. 2012** UTCI stress classes | Bröde 2012 IJB 56:481–494, p. 483 | fixed reference: walking 4 km h⁻¹ (1.1 m s⁻¹), **2.3 MET = 135 W m⁻²**, clothing adapts to Ta (UTCI-Fiala model); reference environment Tmrt = Ta, RH 50 %, wind 0.5 m s⁻¹ **at 10 m** | UTCI takes no person parameters; the framework's icl/work do not enter it |
