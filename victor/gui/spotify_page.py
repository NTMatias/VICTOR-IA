"""Spotify presentation only: commands and playback state remain on the existing owner."""
from PySide6.QtCore import Qt,QSize
from PySide6.QtWidgets import QWidget,QVBoxLayout,QGridLayout,QSlider,QSizePolicy,QLabel
from .panels import SpotifyPage,Columns,label,button
from .ai_settings import section
from .service_cards import CoverArt
from .spotify_embed import SpotifyEmbed


def build_spotify_page(owner):
    page=SpotifyPage();page.content.setContentsMargins(24,18,24,18)
    eyebrow=label('CONEXIONES / SPOTIFY','caption');eyebrow.hide();page.content.addWidget(eyebrow)
    from .widgets import brand_icon
    heading=QGridLayout();mark=QLabel();mark.setPixmap(brand_icon('Spotify',size=56).pixmap(56,56));heading.addWidget(mark,0,0,2,1)
    page.title=label('Spotify','heroGreeting');heading.addWidget(page.title,0,1)
    heading.addWidget(label('Escucha tu música favorita directamente con VICTOR.IA.'),1,1)
    connect=button('Conectar / reconectar',owner.app.connect_spotify,'refresh');heading.addWidget(connect,0,2,2,1);heading.setColumnStretch(1,1)
    page.content.addLayout(heading)
    owner.spotify_now_card,box=section('Reproduciendo ahora','Tu sesión de Spotify.','wave');owner.spotify_now_card.setObjectName('spotifyHero')
    owner.spotify_status=label('Sin reproducción','caption');box.addWidget(owner.spotify_status)
    art=QWidget();art.setMaximumWidth(200);art_box=QVBoxLayout(art);art_box.setContentsMargins(0,0,0,0)
    owner.spotify_cover=CoverArt();art_box.addWidget(owner.spotify_cover)
    controls=QWidget();info=QVBoxLayout(controls);info.setContentsMargins(0,4,0,4);info.setSpacing(10)
    owner.spotify_title=label('Elige una canción','trackTitle');owner.spotify_artist=label('Desde tu biblioteca de Spotify.')
    for text in (owner.spotify_title,owner.spotify_artist):text.setSizePolicy(QSizePolicy.Policy.Ignored,QSizePolicy.Policy.Preferred)
    info.addWidget(owner.spotify_title);info.addWidget(owner.spotify_artist);info.addStretch()
    owner.spotify_now=Columns(art,controls,weights=[1,1],breakpoint=0);box.addWidget(owner.spotify_now)
    timeline=QGridLayout();timeline.setContentsMargins(0,6,0,0)
    owner.spotify_elapsed=label('0:00','caption');owner.spotify_duration=label('0:00','caption')
    owner.spotify_position=QSlider(Qt.Orientation.Horizontal);owner.spotify_position.setRange(0,0)
    owner.spotify_position.setAccessibleName('Posición de reproducción')
    owner.spotify_position.sliderReleased.connect(lambda:owner.app.spotify_command('spotify_seek',{'position':owner.spotify_position.value()}))
    timeline.addWidget(owner.spotify_elapsed,0,0);timeline.addWidget(owner.spotify_position,0,1);timeline.addWidget(owner.spotify_duration,0,2);timeline.setColumnStretch(1,1);box.addLayout(timeline)
    transport=QGridLayout();transport.setContentsMargins(0,8,0,8);transport.setHorizontalSpacing(24)
    owner.spotify_play=button('',lambda:owner.app.player.action('toggle'),'play',True);owner.spotify_play.setObjectName('spotifyMainPlay');owner.spotify_play.setFixedSize(60,60);owner.spotify_play.setAccessibleName('Reproducir / Pausar')
    previous=button('',lambda:owner.app.player.action('spotify_previous'),'previous');previous.setAccessibleName('Canción anterior')
    following=button('',lambda:owner.app.player.action('spotify_next'),'next');following.setAccessibleName('Canción siguiente')
    for widget in (previous,following):widget.setObjectName('musicTransport');widget.setFixedSize(44,44);widget.setIconSize(QSize(25,25))
    transport.setColumnStretch(0,1);transport.addWidget(previous,0,1);transport.addWidget(owner.spotify_play,0,2);transport.addWidget(following,0,3);transport.setColumnStretch(4,1);box.addLayout(transport)
    volume=QGridLayout();volume.addWidget(label('Volumen','caption'),0,0)
    owner.spotify_volume=QSlider(Qt.Orientation.Horizontal);owner.spotify_volume.setRange(0,100);owner.spotify_volume.setAccessibleName('Volumen Spotify')
    owner.spotify_volume.valueChanged.connect(lambda value:owner.app.player.volume.setValue(value));owner.spotify_volume.sliderReleased.connect(lambda:owner.app.player.flush_volume())
    owner.spotify_volume_readout=label('—','caption');volume.addWidget(owner.spotify_volume,0,1);volume.addWidget(owner.spotify_volume_readout,0,2);volume.setColumnStretch(1,1);box.addLayout(volume)
    mini=button('Mostrar / ocultar mini reproductor',owner.toggle_player,'screen');box.addWidget(mini)
    left=QWidget();left_box=QVBoxLayout(left);left_box.setContentsMargins(0,0,0,0);left_box.addWidget(owner.spotify_now_card);left_box.addStretch()
    owner.spotify_embed=SpotifyEmbed(owner.app);owner.spotify_embed.setMinimumHeight(420)
    owner.spotify_columns=Columns(left,owner.spotify_embed,weights=[4,6],breakpoint=900)
    page.content.addWidget(owner.spotify_columns,1);owner.pages['spotify']=page
