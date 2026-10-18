import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

Rectangle {
    id: tile
    required property var colors
    required property string title
    required property string subtitle
    required property string logo
    property color tint: colors.brand
    property string decoration: ""
    default property alias actions: actionRow.data
    signal openRequested()
    implicitHeight: Math.max(204,serviceBody.implicitHeight+44);radius: 16;border.color: tint
    gradient: Gradient {
        orientation: Gradient.Horizontal
        GradientStop { position: 0;color: Qt.tint(tile.colors.inset,Qt.rgba(tile.tint.r,tile.tint.g,tile.tint.b,0.20)) }
        GradientStop { position: 0.55;color: tile.colors.inset }
        GradientStop { position: 1;color: Qt.tint(tile.colors.surface,Qt.rgba(tile.tint.r,tile.tint.g,tile.tint.b,0.18)) }
    }
    Image { visible: tile.decoration!=="";source: tile.decoration;sourceSize: Qt.size(200,200);width: 115;height: 115;anchors.right: parent.right;anchors.bottom: parent.bottom;anchors.margins: 14;opacity: 0.75 }
    ColumnLayout {
        id: serviceBody;anchors.fill: parent;anchors.margins: 22;spacing: 12
        RowLayout {
            Layout.fillWidth: true;spacing: 16
            Image { source: tile.logo;sourceSize: Qt.size(90,90);Layout.preferredWidth: 64;Layout.preferredHeight: 64;fillMode: Image.PreserveAspectFit }
            ColumnLayout {
                Layout.fillWidth: true;spacing: 4
                Text { text: tile.title;color: tile.colors.text;font.pixelSize: 23;font.weight: Font.DemiBold;Layout.fillWidth: true }
                Text { text: tile.subtitle;color: tile.colors.muted;font.pixelSize: 13;Layout.fillWidth: true;wrapMode: Text.Wrap }
            }
            ActionButton { colors: tile.colors;text: "Abrir "+tile.title+" ↗";visible: tile.width>490;onClicked: tile.openRequested() }
            ActionButton { colors: tile.colors;text: "›";round: true;Accessible.name: "Abrir "+tile.title;onClicked: tile.openRequested() }
        }
        Item { Layout.fillHeight: true }
        Flow { id: actionRow;Layout.fillWidth: true;spacing: 8 }
    }
}
