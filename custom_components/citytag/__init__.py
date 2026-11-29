DOMAIN = "citytag"

async def async_setup(hass, config):
    hass.async_create_task(
        hass.helpers.discovery.async_load_platform("device_tracker", DOMAIN, {}, config)
    )
    return True
