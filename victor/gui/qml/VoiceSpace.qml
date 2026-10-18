import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

Rectangle {
    id: root;focus: true
    required property QtObject home
    required property QtObject sections
    property var c: home.state.colors
    property var s: sections.state
    function glyph(name) {return "image://victorHome/icon/"+name+"/accent/"+home.state.themeVersion}
    color: c.background
    ScrollView {
        id: scroll;objectName: "quickVoiceScroll";anchors.fill: parent;anchors.margins: 24;contentWidth: availableWidth;clip: true
        ColumnLayout {
            width: scroll.availableWidth;spacing: 18
            RowLayout {
                Layout.fillWidth: true
                ColumnLayout {Layout.fillWidth: true;Text {text: "Voz";color: root.c.text;font.pixelSize: 36;font.weight: Font.DemiBold} Text {text: "Habla con VICTOR sin interrumpir lo que estás haciendo.";color: root.c.muted;font.pixelSize: 14;Layout.fillWidth: true;wrapMode: Text.Wrap}}
                ActionButton {colors: root.c;text: "Volver al chat";visible: root.width>650;onClicked: home.navigate("home")}
            }
            GridLayout {
                Layout.fillWidth: true;columns: root.width>=1000 ? 2 : 1;columnSpacing: 18;rowSpacing: 18
                GlassCard {
                    colors: root.c;Layout.fillWidth: true;Layout.minimumWidth: 0;Layout.preferredWidth: scroll.availableWidth*0.53;Layout.alignment: Qt.AlignTop;padding: 20
                    RowLayout {
                        Layout.fillWidth: true
                        Image {source: root.glyph("wave");Layout.preferredWidth: 28;Layout.preferredHeight: 28}
                        Text {text: "Sesión de voz";color: root.c.text;font.pixelSize: 15;Layout.fillWidth: true}
                        Text {text: root.s.status;color: root.c.success;font.pixelSize: 13}
                    }
                    Button {
                        id: orb;objectName: "quickVoiceOrb";Layout.fillWidth: true;Layout.preferredHeight: Math.min(330,root.width*0.65);hoverEnabled: true;Accessible.name: "Activar o desactivar micrófono"
                        background: Rectangle {color: "transparent";radius: 18;border.color: orb.activeFocus ? root.c.focus : "transparent"}
                        contentItem: Item {
                            Image {anchors.fill: parent;source: "../assets/voice-orbit.svg";sourceSize: Qt.size(800,420);fillMode: Image.PreserveAspectFit}
                            Row {
                                anchors.centerIn: parent;spacing: 5
                                Repeater {model: 13;delegate: Rectangle {
                                    required property int index;width: 5;radius: 3;anchors.verticalCenter: parent.verticalCenter
                                    height: 6+(1-Math.abs(index-6)/7)*Math.min(85,root.s.outputLevel*115+root.s.inputLevel*115)
                                    gradient: Gradient {GradientStop {position: 0;color: "#D68EFF"} GradientStop {position: 1;color: "#6689FF"}}
                                    Behavior on height {NumberAnimation {duration: 65}}
                                }}
                            }
                        }
                        onPressed: home.microphone("pressed");onReleased: home.microphone("released");onClicked: home.microphone("clicked")
                    }
                    Text {text: "Voz de VICTOR";color: root.c.text;font.pixelSize: 26;font.weight: Font.DemiBold;Layout.alignment: Qt.AlignHCenter}
                    Text {text: root.s.prompt;color: root.c.muted;font.pixelSize: 14;Layout.fillWidth: true;wrapMode: Text.Wrap;horizontalAlignment: Text.AlignHCenter}
                    ActionButton {objectName: "quickVoiceMic";colors: root.c;text: root.s.listening ? "Micrófono activo" : "Activar micrófono";iconSource: root.glyph("mic");Layout.alignment: Qt.AlignHCenter;onClicked: home.microphone("clicked")}
                    Flow {
                        Layout.fillWidth: true;spacing: 8
                        ActionButton {colors: root.c;text: "Silenciar micrófono";onClicked: sections.voiceAction("mute")}
                        ActionButton {objectName: "quickVoiceStop";colors: root.c;text: "Detener";danger: true;onClicked: sections.voiceAction("stop")}
                        ActionButton {colors: root.c;text: root.s.voiceEnabled ? "Voz activada" : "Voz desactivada";onClicked: sections.voiceAction("output")}
                    }
                }
                ColumnLayout {
                    Layout.fillWidth: true;Layout.minimumWidth: 0;Layout.preferredWidth: scroll.availableWidth*0.47;Layout.alignment: Qt.AlignTop;spacing: 14
                    GlassCard {
                        colors: root.c;Layout.fillWidth: true;padding: 20
                        RowLayout {Layout.fillWidth: true;Image {source: root.glyph("wave");Layout.preferredWidth: 26;Layout.preferredHeight: 26} Text {text: "Transcripción en tiempo real";color: root.c.text;font.pixelSize: 17;font.weight: Font.DemiBold;Layout.fillWidth: true;wrapMode: Text.Wrap}}
                        Text {text: "TÚ";color: root.c.accent;font.pixelSize: 12;Layout.topMargin: 16}
                        TextArea {objectName: "quickVoiceTranscript";Layout.fillWidth: true;readOnly: true;selectByMouse: true;textFormat: TextEdit.PlainText;text: root.s.transcript;color: root.c.text;wrapMode: TextEdit.Wrap;font.pixelSize: 14;background: null;padding: 0}
                        Text {text: "VICTOR";color: root.c.accent;font.pixelSize: 12;Layout.topMargin: 16}
                        RowLayout {
                            visible: root.s.music;Layout.fillWidth: true
                            Image {source: root.s.track.cover;Layout.preferredWidth: 58;Layout.preferredHeight: 58}
                            ColumnLayout {Layout.fillWidth: true;Text {text: root.s.track.name;color: root.c.text;font.pixelSize: 15;Layout.fillWidth: true;elide: Text.ElideRight;textFormat: Text.PlainText} Text {text: root.s.track.artists;color: root.c.muted;font.pixelSize: 12;Layout.fillWidth: true;elide: Text.ElideRight;textFormat: Text.PlainText}}
                        }
                        TextArea {visible: !root.s.music;Layout.fillWidth: true;readOnly: true;selectByMouse: true;textFormat: TextEdit.RichText;text: home.markdown(root.s.response,root.c.text);color: root.c.text;wrapMode: TextEdit.Wrap;font.pixelSize: 14;background: null;padding: 0;onLinkActivated: link => home.openLink(link)}
                        ActionButton {visible: root.s.confirmation;colors: root.c;text: "Responder a la confirmación";primary: true;onClicked: sections.voiceAction("confirm")}
                    }
                    GlassCard {
                        colors: root.c;Layout.fillWidth: true;padding: 20
                        Text {text: "Modo de escucha";color: root.c.text;font.pixelSize: 18;font.weight: Font.DemiBold}
                        Text {text: "Elige cómo quieres hablar con VICTOR.";color: root.c.muted;font.pixelSize: 13;Layout.fillWidth: true;wrapMode: Text.Wrap}
                        GridLayout {
                            Layout.fillWidth: true;columns: root.width<650 ? 1 : 3
                            Repeater {
                                model: [{key:"manual",title:"Manual",detail:"Control total"},{key:"push-to-talk",title:"Pulsar para hablar",detail:"Mantén pulsado"},{key:"continua",title:"Continua",detail:"Di VICTOR para activar"}]
                                delegate: Button {
                                    id: mode;required property var modelData;objectName: "quickVoiceMode"+modelData.key;Layout.fillWidth: true;implicitHeight: 98;checkable: true;checked: root.s.mode===modelData.key;onClicked: sections.mode(modelData.key)
                                    background: Rectangle {radius: 12;color: mode.checked ? root.c.selected : root.c.inset;border.width: mode.checked || mode.activeFocus ? 2 : 1;border.color: mode.activeFocus ? root.c.focus : mode.checked ? root.c.brand : root.c.border}
                                    contentItem: ColumnLayout {Text {text: mode.modelData.title;color: root.c.text;font.pixelSize: 13;font.weight: Font.DemiBold;Layout.fillWidth: true;horizontalAlignment: Text.AlignHCenter;wrapMode: Text.Wrap} Text {text: mode.modelData.detail;color: root.c.muted;font.pixelSize: 11;Layout.fillWidth: true;horizontalAlignment: Text.AlignHCenter;wrapMode: Text.Wrap}}
                                }
                            }
                        }
                        Text {text: root.s.recognizer+" · "+root.s.processing;color: root.c.muted;font.pixelSize: 11;Layout.fillWidth: true;wrapMode: Text.Wrap}
                    }
                    GridLayout {
                        Layout.fillWidth: true;columns: root.width<650 ? 1 : 2
                        ActionButton {objectName: "quickVoiceTest";colors: root.c;text: "Probar micrófono";iconSource: root.glyph("mic");Layout.fillWidth: true;onClicked: sections.voiceAction("test")}
                        ActionButton {colors: root.c;text: "Configurar voz y modelo";iconSource: root.glyph("settings");Layout.fillWidth: true;onClicked: home.navigate("voice_settings")}
                    }
                }
            }
        }
    }
}
