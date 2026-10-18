import QtQuick
import QtQuick.Controls

ComboBox {
    id: control
    required property var colors
    implicitWidth: 160
    implicitHeight: 42
    leftPadding: 12;rightPadding: 28
    font.pixelSize: 13
    contentItem: Text { text: control.displayText;color: control.enabled ? control.colors.text : control.colors.disabled;font: control.font;verticalAlignment: Text.AlignVCenter;elide: Text.ElideRight }
    background: Rectangle { color: control.colors.inset;radius: 10;border.width: control.activeFocus ? 2 : 1;border.color: control.activeFocus ? control.colors.focus : control.colors.border }
    indicator: Canvas {
        x: control.width-width-10;y: (control.height-height)/2;width: 12;height: 8
        onPaint: {const ctx=getContext("2d");ctx.reset();ctx.strokeStyle=control.colors.muted;ctx.lineWidth=1.5;ctx.beginPath();ctx.moveTo(1,1);ctx.lineTo(6,6);ctx.lineTo(11,1);ctx.stroke();}
        Connections { target: control;function onColorsChanged() {control.indicator.requestPaint()} }
    }
    delegate: ItemDelegate {
        width: control.width;text: modelData;font: control.font
        contentItem: Text { text: modelData;color: control.colors.text;font: control.font;elide: Text.ElideRight;verticalAlignment: Text.AlignVCenter }
        background: Rectangle { radius: 7;color: parent.highlighted || parent.hovered ? control.colors.selected : control.colors.surface }
        highlighted: control.highlightedIndex===index
    }
    popup: Popup {
        y: control.height+4;width: control.width;padding: 6
        implicitHeight: Math.min(contentItem.implicitHeight+12,280)
        contentItem: ListView { clip: true;implicitHeight: contentHeight;model: control.popup.visible ? control.delegateModel : null;currentIndex: control.highlightedIndex;ScrollIndicator.vertical: ScrollIndicator {} }
        background: Rectangle { color: control.colors.surface;border.color: control.colors.border;radius: 10 }
    }
}
