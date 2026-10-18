import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

Button {
    id: control
    required property var colors
    property string glyph: ""
    property string iconSource: ""
    property bool primary: false
    property bool danger: false
    property bool round: false
    implicitHeight: round ? 44 : 40
    implicitWidth: round ? 44 : Math.max(44,label.implicitWidth + (symbol.visible ? 36 : 0) + 40)
    padding: round ? 8 : text.length ? 10 : 6
    hoverEnabled: true
    Accessible.name: text || glyph
    background: Rectangle {
        radius: control.round ? height / 2 : 11
        gradient: Gradient {
            orientation: Gradient.Horizontal
            GradientStop { position: 0;color: control.primary ? control.down ? control.colors.brand_end : control.colors.brand : control.down ? control.colors.selected : control.hovered ? control.colors.hover : control.colors.surface }
            GradientStop { position: 1;color: control.primary ? control.colors.brand_end : control.down ? control.colors.selected : control.hovered ? control.colors.hover : control.colors.surface }
        }
        opacity: control.enabled ? 1 : 0.45
        border.width: control.activeFocus ? 2 : 1
        border.color: control.activeFocus ? control.colors.focus : control.danger ? control.colors.danger : control.primary ? control.colors.brand_end : control.colors.border
    }
    contentItem: RowLayout {
        spacing: 8
        opacity: control.enabled ? 1 : 0.5
        Image { id: symbol; source: control.iconSource; visible: source != ""; sourceSize: Qt.size(32,32); Layout.preferredWidth: Math.min(22,control.availableWidth); Layout.preferredHeight: Math.min(22,control.availableHeight); Layout.alignment: Qt.AlignHCenter }
        Text { id: label; text: control.text; visible: text != ""; color: control.primary ? control.colors.on_brand : control.danger ? control.colors.danger : control.colors.text; font.pixelSize: 13; font.weight: Font.Medium; Layout.alignment: Qt.AlignHCenter; elide: Text.ElideRight; Layout.fillWidth: true }
    }
}
