import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

Rectangle {
    id: root
    focus: true
    required property QtObject home
    property var c: home.state.colors
    property var music: home.state.music
    function glyph(name,tone) { return "image://victorHome/icon/"+name+"/"+(tone || "accent")+"/"+home.state.themeVersion }
    color: c.background
    GlassCard {
        colors: root.c;anchors.left: parent.left;anchors.right: parent.right;padding: 18
        RowLayout {
            Image { source: root.glyph("wave");Layout.preferredWidth: 30;Layout.preferredHeight: 30 }
            Text { text: "Reproduciendo ahora";font.pixelSize: 20;font.weight: Font.DemiBold;color: root.c.text;Layout.fillWidth: true;wrapMode: Text.Wrap }
        }
        GlassCard {
            colors: root.c;Layout.fillWidth: true;padding: 14
            RowLayout {
                Layout.fillWidth: true;spacing: 18
                Rectangle {
                    objectName: "quickSpotifyCover"
                    Layout.preferredWidth: Math.min(190,root.width*0.43);Layout.preferredHeight: width;radius: 14;color: root.c.selected;clip: true
                    Image { anchors.fill: parent;source: root.music.cover;sourceSize: Qt.size(400,400);fillMode: Image.PreserveAspectCrop }
                    Image { visible: !root.music.cover;anchors.centerIn: parent;width: 60;height: 60;sourceSize: Qt.size(128,128);source: "../assets/spotify.svg" }
                }
                ColumnLayout {
                    Layout.fillWidth: true;spacing: 14
                    Text { objectName: "quickSpotifyTitle";text: root.music.hasTrack ? root.music.title : "Elige una canción";color: root.c.text;font.pixelSize: 23;font.weight: Font.DemiBold;wrapMode: Text.Wrap;Layout.fillWidth: true;textFormat: Text.PlainText }
                    Text { text: root.music.hasTrack ? root.music.artist : "Desde tu biblioteca";color: root.c.muted;font.pixelSize: 16;wrapMode: Text.Wrap;Layout.fillWidth: true;textFormat: Text.PlainText }
                    Text { text: root.music.pending ? "Actualizando…" : root.music.hasTrack ? root.music.playing ? "● Reproduciendo en Spotify" : "● En pausa" : "Sin reproducción";color: root.c.success;font.pixelSize: 12;wrapMode: Text.Wrap;Layout.fillWidth: true }
                }
            }
            RowLayout {
                Layout.fillWidth: true
                Text { text: root.music.elapsed;color: root.c.muted;font.pixelSize: 12 }
                PremiumSlider { colors: root.c;Layout.fillWidth: true;from: 0;to: Math.max(1,root.music.duration);value: root.music.position;enabled: root.music.hasTrack && !root.music.pending;onPressedChanged: if(!pressed)home.seek(Math.round(value));Accessible.name: "Posición de reproducción" }
                Text { text: root.music.total;color: root.c.muted;font.pixelSize: 12 }
            }
            RowLayout {
                Layout.alignment: Qt.AlignHCenter;Layout.topMargin: 8;Layout.bottomMargin: 8;spacing: Math.max(12,root.width*0.06)
                ActionButton { colors: root.c;round: true;glyph: "previous";iconSource: root.glyph("previous","text");enabled: root.music.hasTrack && !root.music.pending;Accessible.name: "Canción anterior";onClicked: home.playerAction("spotify_previous") }
                ActionButton { objectName: "quickSpotifyToggle";colors: root.c;round: true;primary: true;implicitWidth: 66;implicitHeight: 66;glyph: "toggle";iconSource: root.glyph(root.music.playing ? "pause":"play","on_brand");enabled: root.music.hasTrack && !root.music.pending;Accessible.name: root.music.playing ? "Pausar":"Reproducir";onClicked: home.playerAction("toggle") }
                ActionButton { colors: root.c;round: true;glyph: "next";iconSource: root.glyph("next","text");enabled: root.music.hasTrack && !root.music.pending;Accessible.name: "Canción siguiente";onClicked: home.playerAction("spotify_next") }
            }
            RowLayout {
                Layout.fillWidth: true
                Image { source: root.glyph("volume","text");Layout.preferredWidth: 24;Layout.preferredHeight: 24 }
                PremiumSlider { colors: root.c;Layout.fillWidth: true;from: 0;to: 100;stepSize: 1;value: root.music.volume;enabled: root.music.hasTrack;onMoved: home.volume(Math.round(value),false);onPressedChanged: if(!pressed)home.volume(Math.round(value),true);Accessible.name: "Volumen Spotify" }
                Text { text: root.music.hasTrack ? root.music.volume+" %" : "—";color: root.c.muted;font.pixelSize: 12 }
            }
        }
        RowLayout {
            Layout.fillWidth: true
            Image { source: root.glyph("screen");Layout.preferredWidth: 30;Layout.preferredHeight: 30 }
            ColumnLayout { Layout.fillWidth: true;Text { text: "Mostrar mini reproductor";color: root.c.text;font.pixelSize: 14;font.weight: Font.Medium;Layout.fillWidth: true;wrapMode: Text.Wrap } Text { text: "Mantén el reproductor visible en todo momento.";color: root.c.muted;font.pixelSize: 11;Layout.fillWidth: true;wrapMode: Text.Wrap } }
            Switch {
                id: miniSwitch;checked: root.music.available;enabled: root.music.hasTrack;onClicked: home.toggleMini();Accessible.name: "Mostrar mini reproductor"
                indicator: Rectangle {
                    implicitWidth: 48;implicitHeight: 28;radius: 14;y: (miniSwitch.height-height)/2
                    color: miniSwitch.checked ? root.c.brand : root.c.inset;border.color: miniSwitch.activeFocus ? root.c.focus : root.c.border;border.width: miniSwitch.activeFocus ? 2 : 1;opacity: miniSwitch.enabled ? 1 : 0.5
                    Rectangle { width: 20;height: 20;radius: 10;x: miniSwitch.checked ? parent.width-width-4 : 4;y: 4;color: root.c.text }
                }
            }
        }
    }
}
