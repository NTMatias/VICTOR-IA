import QtQuick
import QtQuick.Controls

Slider {
    id: control
    required property var colors
    implicitHeight: 26
    background: Rectangle {
        x: control.leftPadding;y: control.topPadding + control.availableHeight / 2 - height / 2
        implicitWidth: 160;implicitHeight: 5;width: control.availableWidth;height: 5;radius: 3;color: control.colors.border
        Rectangle { width: control.visualPosition * parent.width;height: parent.height;radius: 3;color: control.colors.brand }
    }
    handle: Rectangle {
        x: control.leftPadding + control.visualPosition * (control.availableWidth - width)
        y: control.topPadding + control.availableHeight / 2 - height / 2
        width: control.pressed ? 16 : 12;height: width;radius: width/2
        color: control.enabled ? control.colors.text : control.colors.disabled
        border.width: control.activeFocus ? 2 : 1;border.color: control.colors.accent
    }
}
