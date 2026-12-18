"""Optional read-only UE Editor inspection. No map loading, spawning, saving or actor edits."""
import json

EXPECTED='''light_entry light_checkpoint light_encounter light_anomaly light_exit light_secret
checkpoint_abyss_001 secret_alcove abyss_001_combat_gate'''.split()


def inspect(ue):
    world=ue.get_editor_subsystem(ue.UnrealEditorSubsystem).get_editor_world()
    path=world.get_path_name() if world else ''
    if path.split('.')[0]!='/Game/Eidolon/Maps/AbyssFloor001':
        raise ValueError('Open the saved AbyssFloor001 map in the Editor first')
    def prop(obj,key):
        try:
            v=obj.get_editor_property(key)
        except Exception:
            return None
        return v if isinstance(v,(str,float,int,bool)) else str(v)
    def vec(p):
        return [p.x,p.y,p.z]
    records={key:[] for key in EXPECTED}
    extra=[]
    for actor in ue.get_editor_subsystem(ue.EditorActorSubsystem).get_all_level_actors():
        label=actor.get_actor_label()
        tags={str(t) for t in actor.get_editor_property('tags')}
        names=sorted(set(EXPECTED)&(tags|{label}))
        if not names:
            if isinstance(actor,ue.PointLight):
                extra.append(label)
            continue
        row={'label':label,'world_cm':vec(actor.get_actor_location()),'tags':sorted(tags)}
        component=actor.get_component_by_class(ue.PointLightComponent)
        if component:
            row['light_cm']=vec(component.get_world_location())
            row.update({name:prop(component,name) for name in ('mobility','intensity','intensity_units',
                 'attenuation_radius','source_radius','use_inverse_squared_falloff','cast_shadows','visible')})
        for name in names:
            records[name].append(row)
    result={'map':path,'engine':ue.SystemLibrary.get_engine_version(),'records':records,
            'other_point_lights':sorted(extra),'missing_or_duplicate':[k for k,v in records.items() if len(v)!=1]}
    for key,value in result.items():
        if key=='records':
            for name,rows in value.items():
                ue.log('R13 '+name+' '+json.dumps(rows,sort_keys=True))
        else:
            ue.log('R13 '+key+' '+json.dumps(value))
    return result


if __name__=='__main__':
    import unreal
    inspect(unreal)
