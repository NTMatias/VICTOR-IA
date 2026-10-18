import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

Rectangle {
    id: tile
    required property var colors
    required property var home
    required property string title
    required property string description
    required property string logo
    required property string status
    required property color tint
    property var actionColors: Object.assign({},colors,{brand:tint,brand_end:title==="Google" ? colors.brand_end : Qt.darker(tint,1.35)})
    default property alias shortcuts: shortcutsFlow.data
    signal openRequested()
    implicitHeight: Math.max(212,body.implicitHeight+36);radius: 15;border.color: Qt.rgba(tint.r,tint.g,tint.b,0.65)
    gradient: Gradient {
        orientation: Gradient.Horizontal
        GradientStop { position: 0;color: Qt.tint(tile.colors.inset,Qt.rgba(tile.tint.r,tile.tint.g,tile.tint.b,0.08)) }
        GradientStop { position: 1;color: Qt.tint(tile.colors.inset,Qt.rgba(tile.tint.r,tile.tint.g,tile.tint.b,0.13)) }
    }
    Image { source: tile.logo;sourceSize: Qt.size(220,220);width: 172;height: 172;anchors.right: parent.right;anchors.top: parent.top;anchors.margins: 18;opacity: 0.15 }
    ColumnLayout {
        id: body;anchors.fill: parent;anchors.margins: 20;spacing: 14
        RowLayout {
            Layout.fillWidth: true;spacing: 18
            Rectangle { Layout.preferredWidth: 64;Layout.preferredHeight: 64;radius: 24;color: Qt.rgba(tile.tint.r,tile.tint.g,tile.tint.b,0.12)
                Image { anchors.centerIn: parent;width: 48;height: 48;source: tile.logo;sourceSize: Qt.size(96,96) }
            }
            ColumnLayout { Layout.fillWidth: true;Text { text: tile.title;color: tile.colors.text;font.pixelSize: 23;font.weight: Font.DemiBold } Text { text: tile.description;color: tile.colors.muted;font.pixelSize: 13;Layout.fillWidth: true;wrapMode: Text.Wrap } }
        }
        Flow { id: shortcutsFlow;Layout.fillWidth: true;spacing: 8 }
        GridLayout {
            Layout.fillWidth: true;columns: tile.width<470 ? 1 : 2
            Text { text: tile.status;color: tile.colors.muted;Layout.fillWidth: true;wrapMode: Text.Wrap;font.pixelSize: 12;textFormat: Text.PlainText }
            ActionButton { colors: tile.actionColors;text: "Abrir "+tile.title+" ↗";primary: true;implicitWidth: 205;onClicked: tile.openRequested() }
        }
    }
}
