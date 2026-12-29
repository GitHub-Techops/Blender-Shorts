import unreal
s = unreal.get_editor_subsystem(unreal.MetaHumanCharacterEditorSubsystem)
r = unreal.AssetRegistryHelpers.get_asset_registry(); r.search_all_assets(True)
p = [str(a.asset_name) for a in r.get_assets_by_path("/MetaHumanCharacter/Optional/Presets", True)]
c = [str(a.asset_name) for a in r.get_assets_by_path("/MetaHumanCharacter/Optional/Clothing", True) if str(a.asset_name).startswith("WI_")]
h = [str(a.asset_name) for a in r.get_assets_by_path("/MetaHumanCharacter/Optional/Grooms/Bindings/Hair", True) if str(a.asset_name).startswith("WI_")]
unreal.log(f"HELLO subsystem={s is not None} engine={unreal.SystemLibrary.get_engine_version()} presets={len(p)} clothing={c} hair={h}")
