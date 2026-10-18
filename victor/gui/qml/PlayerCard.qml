import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

GlassCard {
    id: player
    required property var home
    property var music: home.state.music
    function glyph(name, tone) { return "image://victorHome/icon/"+name+"/"+(tone || "accent")+"/"+home.state.themeVersion }
    RowLayout {
        Layout.fillWidth: true
        Image { source: "../assets/spotify.svg";Layout.preferredWidth: 23;Layout.preferredHeight: 23 }
        Text { text: "Spotify"; color: player.colors.text; font.pixelSize: 14; font.weight: Font.DemiBold; Layout.fillWidth: true }
        ActionButton { objectName: "quickPlayerOpen";colors: player.colors; glyph: "fullscreen"; iconSource: player.glyph("fullscreen"); implicitWidth: 30; implicitHeight: 30; Accessible.name: "Abrir Spotify"; onClicked: home.playerAction("open") }
        ActionButton { objectName: "quickPlayerDismiss";colors: player.colors; glyph: "close"; iconSource: player.glyph("close"); implicitWidth: 30; implicitHeight: 30; Accessible.name: "Ocultar mini reproductor"; onClicked: home.playerAction("dismiss") }
    }
    RowLayout {
        Layout.fillWidth: true
        Rectangle {
            Layout.preferredWidth: 60;Layout.preferredHeight: 60;radius: 12;color: player.colors.selected;clip: true
            Image { anchors.fill: parent; source: player.music.cover; sourceSize: Qt.size(120,120); fillMode: Image.PreserveAspectCrop }
            Image { anchors.centerIn: parent; width: 28;height: 28;source: player.glyph("play");visible: player.music.cover === "" }
        }
        ColumnLayout {
            Layout.fillWidth: true;spacing: 4
            Text { text: player.music.title; color: player.colors.text; font.pixelSize: 14; font.weight: Font.DemiBold; Layout.fillWidth: true; elide: Text.ElideRight; textFormat: Text.PlainText }
            Text { text: player.music.pending ? "Actualizando Spotify…" : player.music.artist; color: player.colors.muted; font.pixelSize: 12; Layout.fillWidth: true; elide: Text.ElideRight; textFormat: Text.PlainText }
        }
    }
    RowLayout {
        Layout.fillWidth: true;spacing: 7
        Text { text: player.music.elapsed; color: player.colors.muted; font.pixelSize: 11 }
        PremiumSlider { colors: player.colors;id: seek; objectName: "quickPlayerSeek"; Layout.fillWidth: true; from: 0;to: Math.max(1,player.music.duration);value: player.music.position;enabled: !player.music.pending; onPressedChanged: if (!pressed) home.seek(Math.round(value)) }
        Text { text: player.music.total; color: player.colors.muted; font.pixelSize: 11 }
    }
    RowLayout {
        Layout.alignment: Qt.AlignHCenter;spacing: 20
        ActionButton { colors: player.colors;glyph: "previous";iconSource: player.glyph("previous","text");round: true;enabled: !player.music.pending;Accessible.name: "Canción anterior";onClicked: home.playerAction("spotify_previous") }
        ActionButton { objectName: "quickPlayerToggle";colors: player.colors;glyph: "toggle";iconSource: player.glyph(player.music.playing ? "pause":"play","on_brand");primary: true;round: true;implicitWidth: 48;implicitHeight: 48;enabled: !player.music.pending;Accessible.name: player.music.playing ? "Pausar":"Reproducir";onClicked: home.playerAction("toggle") }
        ActionButton { colors: player.colors;glyph: "next";iconSource: player.glyph("next","text");round: true;enabled: !player.music.pending;Accessible.name: "Canción siguiente";onClicked: home.playerAction("spotify_next") }
    }
    RowLayout {
        Layout.fillWidth: true
        Image { source: player.glyph("volume");Layout.preferredWidth: 20;Layout.preferredHeight: 20 }
        PremiumSlider { colors: player.colors;objectName: "quickPlayerVolume";Layout.fillWidth: true;from: 0;to: 100;stepSize: 1;value: player.music.volume;onMoved: home.volume(Math.round(value),false);onPressedChanged: if (!pressed) home.volume(Math.round(value),true);Accessible.name: "Volumen Spotify" }
        Text { text: player.music.volume+" %";color: player.colors.muted;font.pixelSize: 11 }
    }
}
