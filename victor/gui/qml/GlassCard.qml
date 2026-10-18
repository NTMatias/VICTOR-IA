import QtQuick
import QtQuick.Layouts

Rectangle {
    id: card
    required property var colors
    property int padding: 16
    default property alias contents: body.data
    implicitHeight: body.implicitHeight + padding * 2
    radius: 17
    border.color: colors.border
    gradient: Gradient {
        GradientStop { position: 0; color: card.colors.surface }
        GradientStop { position: 1; color: card.colors.inset }
    }
    ColumnLayout { id: body; anchors.fill: parent; anchors.margins: card.padding; spacing: 12 }
}
