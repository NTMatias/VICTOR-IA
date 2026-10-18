import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

Item {
    id: bubble
    required property var home
    required property var colors
    required property string speaker
    required property var parts
    required property var attachment
    required property var music
    required property string clockLabel
    required property int rowId
    required property string plainText
    TextMetrics { id: userMeasure;text: bubble.plainText;font.pixelSize: 15 }
    implicitHeight: box.implicitHeight + 12
    Rectangle {
        visible: bubble.speaker !== "user";width: 38;height: 40;radius: 10
        gradient: Gradient { GradientStop { position: 0;color: bubble.colors.brand } GradientStop { position: 1;color: bubble.colors.brand_end } }
        Text { anchors.centerIn: parent;text: "V";font.pixelSize: 27;font.bold: true;color: bubble.colors.on_brand }
    }
    Rectangle {
        id: box
        width: bubble.speaker === "user" ? Math.min(parent.width * 0.82,Math.max(190,userMeasure.width+30)) : parent.width - 52
        anchors.right: parent.right
        implicitHeight: body.implicitHeight + (bubble.speaker === "user" ? 24 : 4)
        radius: 15;color: bubble.speaker === "user" ? bubble.colors.selected : "transparent"
        border.color: bubble.speaker === "user" ? bubble.colors.border : "transparent"
        ColumnLayout {
            id: body;width: parent.width - (bubble.speaker === "user" ? 28 : 0)
            anchors.horizontalCenter: parent.horizontalCenter;y: bubble.speaker === "user" ? 12 : 0;spacing: 12
            Text { text: (bubble.speaker === "user" ? "TÚ" : "VICTOR") + "  ·  " + bubble.clockLabel;color: bubble.colors.muted;font.pixelSize: 11;Layout.fillWidth: true;horizontalAlignment: bubble.speaker === "user" ? Text.AlignRight : Text.AlignLeft }
            Repeater {
                model: bubble.parts
                delegate: ColumnLayout {
                    id: part
                    required property string partKind
                    required property string partText
                    required property string partLanguage
                    readonly property var modelData: ({kind:partKind,text:partText,language:partLanguage})
                    required property int index
                    Layout.fillWidth: true;spacing: 0
                    TextArea {
                        visible: part.modelData.kind === "text";Layout.fillWidth: true;implicitHeight: visible ? contentHeight + 2 : 0
                        padding: 0;readOnly: true;selectByMouse: true;textFormat: bubble.speaker === "user" ? TextEdit.PlainText : TextEdit.RichText
                        text: part.modelData.kind === "text" ? bubble.speaker === "user" ? part.modelData.text : bubble.home.markdown(part.modelData.text,bubble.colors.text) : "";color: bubble.colors.text;font.pixelSize: 15;wrapMode: TextEdit.Wrap
                        selectionColor: bubble.colors.selected;selectedTextColor: bubble.colors.text;background: null
                        onLinkActivated: link => bubble.home.openLink(link)
                    }
                    Rectangle {
                        visible: part.modelData.kind === "code";Layout.fillWidth: true;implicitHeight: visible ? codeBody.implicitHeight+20 : 0
                        color: bubble.colors.inset;border.color: bubble.colors.border;radius: 12
                        ColumnLayout {
                            id: codeBody;anchors.fill: parent;anchors.margins: 10;spacing: 8
                            RowLayout {
                                Layout.fillWidth: true
                                Text { text: part.modelData.language;color: bubble.colors.muted;font.pixelSize: 12;Layout.fillWidth: true }
                                ActionButton { colors: bubble.colors;text: "Copiar";implicitHeight: 30;onClicked: bubble.home.copyCode(bubble.rowId,part.index) }
                            }
                            ScrollView {
                                id: sourceScroll;Layout.fillWidth: true;Layout.preferredHeight: Math.min(300,source.contentHeight+18);clip: true
                                contentWidth: Math.max(availableWidth,source.implicitWidth);contentHeight: source.contentHeight+18
                                TextArea { id: source;objectName: part.modelData.kind === "code" ? "quickCodeSource" : "";text: part.modelData.kind === "code" ? part.modelData.text : "";readOnly: true;selectByMouse: true;textFormat: TextEdit.PlainText;wrapMode: TextEdit.NoWrap;font.family: "Consolas";font.pixelSize: 13;color: bubble.colors.text;padding: 2;background: null;Accessible.name: "Código " + part.modelData.language;function refreshSyntax() { if (part.modelData.kind === "code") bubble.home.highlight(textDocument) }
                                    Component.onCompleted: Qt.callLater(refreshSyntax); onTextChanged: Qt.callLater(refreshSyntax) }
                            }
                        }
                    }
                }
            }
            GlassCard {
                colors: bubble.colors;visible: Object.keys(bubble.music).length > 0;Layout.fillWidth: true;implicitHeight: visible ? 90 : 0
                RowLayout {
                    Layout.fillWidth: true;spacing: 14
                    Rectangle {
                        Layout.preferredWidth: 58;Layout.preferredHeight: 58;radius: 9;color: bubble.colors.selected
                        Image { objectName: "quickMessageCover";anchors.fill: parent;source: bubble.music.cover || "";fillMode: Image.PreserveAspectFit }
                        Image { visible: !bubble.music.cover;anchors.centerIn: parent;width: 30;height: 30;sourceSize: Qt.size(60,60);source: "../assets/spotify.svg" }
                    }
                    ColumnLayout {
                        Layout.fillWidth: true
                        Text { text: bubble.music.name || "Spotify";font.pixelSize: 16;font.bold: true;color: bubble.colors.text;textFormat: Text.PlainText;Layout.fillWidth: true;elide: Text.ElideRight }
                        Text { text: bubble.music.artists || bubble.music.status || "";color: bubble.colors.muted;textFormat: Text.PlainText;Layout.fillWidth: true;elide: Text.ElideRight }
                    }
                }
            }
            ColumnLayout {
                visible: !!bubble.attachment.url;Layout.fillWidth: true
                Image { source: bubble.attachment.url || "";Layout.fillWidth: true;Layout.preferredHeight: visible ? Math.min(420,width) : 0;sourceSize: Qt.size(800,800);fillMode: Image.PreserveAspectFit;asynchronous: true }
                RowLayout {
                    ActionButton { colors: bubble.colors;text: "Ver imagen";onClicked: bubble.home.imageAction(bubble.rowId,"view") }
                    ActionButton { colors: bubble.colors;text: "Guardar como…";onClicked: bubble.home.imageAction(bubble.rowId,"save") }
                }
            }
        }
    }
}
