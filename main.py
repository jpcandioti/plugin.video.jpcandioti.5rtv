# -*- coding: utf-8 -*-
# Module: plugin.video.jpcandioti.5rtv
# Author: Juan Pablo Candioti - @JPCandioti
# Site: https://github.com/jpcandioti/plugin.video.jpcandioti.5rtv
# Created on: 2020-03-21

import json
import sys
from urllib.parse import parse_qsl, urlencode
from urllib.request import Request, urlopen

import xbmc
import xbmcaddon
import xbmcgui
import xbmcplugin

_url = sys.argv[0]
_handle = int(sys.argv[1])

# Player embebido en https://rtsmedios.com.ar/rts-medios-en-vivo/
RESTREAM_TOKEN      = '6897bfdca0d64fac8b50ddb117ce7bf6'
RESTREAM_API_URL    = 'https://player-backend.restream.io/public/videos/' + RESTREAM_TOKEN + '?instant=true'
USER_AGENT          = 'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0 Safari/537.36'

YOUTUBE_ADDON       = 'plugin.video.youtube'
YOUTUBE_CHANNEL     = 'UCCvR_NFSKLkPM-7zbGV2Ckg'
# Parámetro de InnerTube que abre la pestaña "Listas de reproducción" de un canal
# (usado por plugin.video.youtube >= 8.0.0).
YOUTUBE_PLAYLISTS_TAB = 'EglwbGF5bGlzdHMYAyABcADyBgkKB0IAogECCAE='


def build_url(**query):
    return _url + '?' + urlencode(query)


def mainlist():
    listing = []

    list_item = xbmcgui.ListItem(label='En vivo')
    list_item.setArt({'icon': 'DefaultTVShows.png'})
    list_item.setProperty('IsPlayable', 'true')
    list_item.setInfo(type='video', infoLabels={'title': 'RTS Medios en vivo'})
    listing.append((build_url(action='live'), list_item, False))

    list_item = xbmcgui.ListItem(label='Programas emitidos')
    list_item.setArt({'icon': 'DefaultVideoPlaylists.png'})
    url = youtube_playlists_url()
    listing.append((url, list_item, True))

    xbmcplugin.addDirectoryItems(_handle, listing, len(listing))
    xbmcplugin.endOfDirectory(_handle)


def youtube_major_version():
    try:
        version = xbmcaddon.Addon(YOUTUBE_ADDON).getAddonInfo('version')
        return int(version.split('.')[0])
    except (RuntimeError, ValueError):
        return 0


def youtube_playlists_url():
    """URL de las playlists del canal según la versión del addon de YouTube.

    Desde la versión 8.0.0 el addon de YouTube cambió sus rutas y ya no
    reconoce channel/<id>/playlists/, por lo que se usa su ruta "browse"
    apuntando a la pestaña de listas de reproducción del canal.
    """
    if youtube_major_version() >= 8:
        return 'plugin://' + YOUTUBE_ADDON + '/browse?' + urlencode({
            'id': YOUTUBE_CHANNEL,
            'params': YOUTUBE_PLAYLISTS_TAB,
            'title': 'Programas emitidos',
        })
    return 'plugin://' + YOUTUBE_ADDON + '/channel/' + YOUTUBE_CHANNEL + '/playlists/'


def get_live_url():
    """Obtiene la URL HLS firmada del streaming en vivo.

    La URL incluye un token que vence a las pocas horas, por eso se pide
    una nueva cada vez que se inicia la reproducción.
    """
    request = Request(RESTREAM_API_URL, headers={
        'User-Agent': USER_AGENT,
        'Origin': 'https://player.restream.io',
        'Referer': 'https://player.restream.io/',
    })
    response = urlopen(request, timeout=15)
    data = json.loads(response.read().decode('utf-8'))
    return data.get('videoUrlHls') or data.get('backupVideoUrlHls')


def play_live():
    try:
        stream_url = get_live_url()
    except Exception as e:
        xbmc.log('[5RTV] Error obteniendo el streaming en vivo: %s' % e, xbmc.LOGERROR)
        stream_url = None

    if not stream_url:
        xbmcgui.Dialog().notification('RTS Medios', 'No hay transmisión en vivo disponible', xbmcgui.NOTIFICATION_ERROR)
        xbmcplugin.setResolvedUrl(_handle, False, xbmcgui.ListItem())
        return

    if not xbmc.getCondVisibility('System.HasAddon(inputstream.adaptive)'):
        xbmc.log('[5RTV] inputstream.adaptive no está instalado o habilitado', xbmc.LOGERROR)
        xbmcgui.Dialog().ok('RTS Medios', 'Para ver la transmisión en vivo es necesario instalar y habilitar el addon "InputStream Adaptive".')
        xbmcplugin.setResolvedUrl(_handle, False, xbmcgui.ListItem())
        return

    # El stream es HLS con segmentos fMP4 y audio en pista separada: el
    # demuxer ffmpeg de Kodi no logra abrirlo, se usa inputstream.adaptive.
    list_item = xbmcgui.ListItem(path=stream_url)
    list_item.setMimeType('application/vnd.apple.mpegurl')
    list_item.setContentLookup(False)
    list_item.setProperty('inputstream', 'inputstream.adaptive')
    if kodi_version() < 21:
        list_item.setProperty('inputstream.adaptive.manifest_type', 'hls')
    list_item.setProperty('inputstream.adaptive.stream_headers', 'User-Agent=' + USER_AGENT)
    xbmcplugin.setResolvedUrl(_handle, True, list_item)


def kodi_version():
    try:
        return int(xbmc.getInfoLabel('System.BuildVersion').split('.')[0])
    except ValueError:
        return 0


def router(paramstring):
    params = dict(parse_qsl(paramstring))
    if params.get('action') == 'live':
        play_live()
    else:
        mainlist()


if __name__ == '__main__':
    router(sys.argv[2][1:])
