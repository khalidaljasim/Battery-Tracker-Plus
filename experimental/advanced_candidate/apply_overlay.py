"""Apply experimental modules to a LOCAL copy of the known BM7 branch.
Refuse unexpected source layouts; never contact GitHub or a running HA instance.
"""
from pathlib import Path
import argparse
import shutil
import json
import yaml

ROOT=Path(__file__).resolve().parent

def replace_once(text, old, new):
    if text.count(old)!=1:
        raise ValueError(f'Expected exactly one source marker: {old!r}')
    return text.replace(old,new,1)

def apply(repo):
    path=Path(repo)/'custom_components'/'bm7'
    coordinator=path/'coordinator.py'; init=path/'__init__.py'; manifest=path/'manifest.json'; sensor=path/'sensor.py'
    c=coordinator.read_text(); i=init.read_text(); m=json.loads(manifest.read_text()); se=sensor.read_text()
    c=replace_once(c,'import time\n','import time\nimport asyncio\n')
    c=replace_once(c,'        self.poll_stats = PollStats()','        self.operation_lock = asyncio.Lock()\n        self.poll_stats = PollStats()')
    c=replace_once(c,'    async def _async_update_data(self) -> dict:',
        '    async def _async_update_data(self) -> dict:\n        async with self.operation_lock:\n            result = await self._async_poll_locked()\n            manager = getattr(self, "advanced_manager", None)\n            if manager is not None:\n                try:\n                    events = await manager.observe_soc_locked(result.get("device_percentage"))\n                    for event in events:\n                        self.hass.bus.async_fire("bm7_soc_alarm", {**event, "entry_id":self.config_entry.entry_id})\n                    updates = await manager.observe_periodic_locked(result.get("device_percentage"), result.get("device_state"), result.get("voltage_device"), soc_alarm=bool(events))\n                    for event in updates:\n                        self.hass.bus.async_fire("bm7_battery_notification", {**event, "entry_id":self.config_entry.entry_id})\n                except Exception:\n                    _LOGGER.warning("BM7 local alarm processing failed", exc_info=True)\n            return result\n\n    async def _async_poll_locked(self) -> dict:')
    i=replace_once(i,'from .coordinator import BM7DataUpdateCoordinator','from .coordinator import BM7DataUpdateCoordinator\nfrom .advanced import setup_manager, register_services')
    i=replace_once(i,'    entry.runtime_data = BM7Data(coordinator)','    await setup_manager(coordinator)\n    entry.runtime_data = BM7Data(coordinator)\n    await register_services(hass)')
    if '    unload_ok: bool = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)' in i:
        i=replace_once(i,'    unload_ok: bool = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)',
            '    manager = entry.runtime_data.coordinator.advanced_manager\n'
            '    try:\n'
            '        await manager.close()\n'
            '        unload_ok: bool = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)\n'
            '    except BaseException:\n'
            '        manager.reopen()\n'
            '        raise\n'
            '    if not unload_ok:\n'
            '        manager.reopen()')
    else:
        raise ValueError('Unexpected unload implementation')
    i=replace_once(i,'    entry.async_on_unload(entry.add_update_listener(async_reload_entry))',
        '    entry.async_on_unload(entry.add_update_listener(async_reload_entry))\n'
        '    try:\n'
        '        await coordinator.advanced_manager.restore_history_schedule()\n'
        '    except Exception:\n'
        '        _LOGGER.warning("Could not restore experimental schedule", exc_info=True)')
    se=replace_once(se,'    async_add_entities(entities)','    from .advanced_sensor import candidate_sensors\n    entities.extend(candidate_sensors(coordinator))\n    async_add_entities(entities)')
    services=path/'services.yaml'
    original_services=services.read_text() if services.exists() else ''
    new_services=(ROOT/'overlay/custom_components/bm7/services_advanced.yaml').read_text()
    old_map=yaml.safe_load(original_services) or {}
    new_map=yaml.safe_load(new_services)
    if not isinstance(old_map,dict) or set(old_map).intersection(new_map):
        raise ValueError('Unexpected or overlapping service definitions')
    merged_services=yaml.safe_dump({**old_map,**new_map},sort_keys=False)
    # Keep the standard runtime dependency declared by HA; the toolkit uses
    # cryptography, already a core dependency of HA. No new pinned package.
    if m.get('domain')!='bm7': raise ValueError('Unexpected domain')
    m['version'] = '1.0.4-beta.12'
    const=path/'const.py'
    constants=replace_once(const.read_text(),'VERSION = "1.0.3"','VERSION = "1.0.4-beta.12"')
    compile(constants,str(const),'exec')
    target=path/'advanced_toolkit'
    if target.exists() or (path/'advanced.py').exists(): raise ValueError('Overlay already present')
    compile(c,str(coordinator),'exec'); compile(i,str(init),'exec'); compile(se,str(sensor),'exec')
    shutil.copytree(ROOT/'btr_dev',target,ignore=shutil.ignore_patterns('__pycache__','__main__.py','store.py'))
    for name in ('advanced.py','advanced_sensor.py'):
        shutil.copy2(ROOT/'overlay/custom_components/bm7'/name,path/name)
    coordinator.write_text(c); init.write_text(i); sensor.write_text(se); services.write_text(merged_services)
    manifest.write_text(json.dumps(m, indent=2) + '\n')
    const.write_text(constants)

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('local_repository');a=p.parse_args();apply(a.local_repository)
