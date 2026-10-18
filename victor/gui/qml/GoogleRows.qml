import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

ColumnLayout {
    id: rows
    required property var colors
    required property var entries
    property string emptyText: ""
    property string logo: ""
    property bool compact: false
    signal activated(int index)
    Layout.fillWidth: true;spacing: 5
    Text { visible: rows.entries.length===0;text: rows.emptyText;color: rows.colors.muted;font.pixelSize: 13;Layout.fillWidth: true;wrapMode: Text.Wrap;Layout.topMargin: 10;Layout.bottomMargin: 10 }
    Repeater {
        model: rows.entries
        delegate: Button {
            id: entry;required property var modelData
            Layout.fillWidth: true;implicitHeight: rows.compact ? 55 : 66;hoverEnabled: true
            enabled: modelData.openable;Accessible.name: modelData.title;onClicked: rows.activated(modelData.index)
            background: Rectangle { radius: 9;color: entry.down ? rows.colors.selected : entry.hovered ? rows.colors.hover : rows.colors.inset;border.color: entry.activeFocus ? rows.colors.focus : "transparent" }
            contentItem: RowLayout {
                spacing: 12
                Rectangle { visible: rows.compact;Layout.preferredWidth: 4;Layout.fillHeight: true;radius: 2;color: rows.colors.brand }
                Image { visible: !rows.compact;source: rows.logo;sourceSize: Qt.size(48,48);Layout.preferredWidth: 32;Layout.preferredHeight: 32 }
                ColumnLayout {
                    Layout.fillWidth: true;spacing: 3
                    Text { text: entry.modelData.title;textFormat: Text.PlainText;color: rows.colors.text;font.pixelSize: 13;font.weight: Font.Medium;Layout.fillWidth: true;elide: Text.ElideRight }
                    Text { text: entry.modelData.subtitle;textFormat: Text.PlainText;color: rows.colors.muted;font.pixelSize: 12;Layout.fillWidth: true;elide: Text.ElideRight }
                }
                Text { text: "↗";color: rows.colors.muted;font.pixelSize: 16 }
            }
        }
    }
}
