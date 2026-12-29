"""The specs of our people. MEN / WOMEN = average used to keep a mixed face distinctive."""
import mh
MEN = "Bruce Kelvin Lorenzo Orlando Victor Walter Trey".split(); WOMEN = "Aera Celeste Etta Jelena Sunita Vivian Tuya".split(); G = mh.W
import unreal; LC = unreal.LinearColor
def man(parts, hair, u, v, tex, push=1.15, beard="S_Stubble", mel=.74): return dict(face=mh.mix(parts, push, MEN), body=dict(height=187, masculine_feminine=-1.3, muscularity=1.0, fat=-.7), skin=dict(u=u, v=v, face_texture_index=tex, body_texture_index=2, roughness=1.04),
    iris=dict(global_saturation=.6, primary_color_u=.45, primary_color_v=.45, secondary_color_u=.35, secondary_color_v=.5), wear=[("Hair", f"{G}/Hair/WI_Hair_{hair}", dict(Melanin=mel)), ("Beard", f"{G}/Beards/WI_Beard_{beard}", dict(Melanin=.92)), ("Mustache", f"{G}/Mustaches/WI_Mustache_{beard}", dict(Melanin=.95)), ("Eyelashes", f"{G}/Eyelashes/WI_Eyelashes_S_Fine", {}), ("Peachfuzz", f"{G}/Peachfuzz/WI_Peachfuzz_M_Thin", {}), ("Eyebrows", f"{G}/Eyebrows/WI_Eyebrows_M_Full", dict(Melanin=.93)), ("Outfits", "/MetaHumanCharacter/Optional/Clothing/WI_DefaultGarment", dict(PrimaryColorShirt=LC(.004, .007, .012), SecondaryColorShirt=LC(.003, .005, .009)))])
def woman(parts, hair, u, v, tex, push=1.12, mel=.70, red=.35): return dict(face=mh.mix(parts, push, WOMEN), body=dict(height=168, masculine_feminine=.9, fat=-.6, muscularity=-.4), skin=dict(u=u, v=v, face_texture_index=tex, body_texture_index=1, roughness=1.04), freckles=dict(density=.5, strength=.42, saturation=.6, tone_shift=.5, mask=unreal.MetaHumanCharacterFrecklesMask.TYPE1),
    iris=dict(global_saturation=.85, primary_color_u=.70, primary_color_v=.50, secondary_color_u=.56, secondary_color_v=.55), wear=[("Hair", f"{G}/Hair/WI_Hair_{hair}", dict(Melanin=mel, Redness=red)), ("Eyelashes", f"{G}/Eyelashes/WI_Eyelashes_L_SlightCurl", {}), ("Peachfuzz", f"{G}/Peachfuzz/WI_Peachfuzz_M_Thin", {}), ("Eyebrows", f"{G}/Eyebrows/WI_Eyebrows_M_Natural", dict(Melanin=.88)), ("Outfits", "/MetaHumanCharacter/Optional/Clothing/WI_DefaultGarment", dict(PrimaryColorShirt=LC(.42, .36, .29)))])
SPECS = dict(
    man_a=lambda: man(dict(Orlando=.4, Bruce=.35, Victor=.25), "S_SweptUp", .34, .45, 37, 1.3),
    man_b=lambda: man(dict(Lorenzo=.45, Trey=.3, Mateo=.25), "S_SlickBack", .36, .5, 27, 1.35),
    man_c=lambda: man(dict(Walter=.4, Bruce=.35, Mikel=.25), "S_Casual", .33, .55, 23, 1.35),
    woman_a=lambda: woman(dict(Vivian=.4, Celeste=.35, Sunita=.25), "L_MessyClumps", .25, .5, 99, 1.25),
    woman_b=lambda: woman(dict(Etta=.45, Jelena=.3, Celeste=.25), "M_Layered", .24, .55, 58, 1.35),
    woman_c=lambda: woman(dict(Tuya=.35, Jelena=.35, Ada=.3), "M_BobMessy", .28, .5, 17, 1.3))
# the user's choice, 2026-12-29
SPECS.update(hero=SPECS["man_c"], heroine=SPECS["woman_a"])
