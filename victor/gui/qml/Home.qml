import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

Rectangle {
    id: root
    focus: true
    required property QtObject home
    property var s: home.state
    property var c: s.colors
    property bool sideVisible: width >= 1020 && s.showSide
    color: c.background
    Image { anchors.right: parent.right;anchors.rightMargin: root.sideVisible ? 370 : 0;anchors.top: parent.top;width: 620;height: 310;source: "../assets/hero-orbs.svg";sourceSize: Qt.size(1240,620);opacity: root.c.background==="#090B16" ? 1 : 0.2 }
    function glyph(name,tone) { return "image://victorHome/icon/"+name+"/"+(tone || "accent")+"/"+s.themeVersion }
    function sendDraft() { home.submit(composer.text) }
    Component { id: playerComponent;PlayerCard { colors: root.c;home: root.home } }
    RowLayout {
        anchors.fill: parent;anchors.margins: 18;spacing: 20
        ColumnLayout {
            id: center;Layout.fillWidth: true;Layout.fillHeight: true;spacing: 16
            Item {
                Layout.fillWidth: true;Layout.preferredHeight: root.height < 620 ? 84 : 116;clip: true
                ColumnLayout {
                    anchors.left: parent.left;anchors.right: parent.right;anchors.top: parent.top;anchors.topMargin: 16;spacing: 9
                    Text { text: root.s.greeting;color: root.c.text;font.pixelSize: center.width>700 ? 36 : 29;font.weight: Font.DemiBold;Layout.fillWidth: true;elide: Text.ElideRight;textFormat: Text.PlainText }
                    Text { text: "¿En qué puedo ayudarte hoy?";color: root.c.muted;font.pixelSize: 21;Layout.fillWidth: true;elide: Text.ElideRight }
                }
            }
            GlassCard {
                colors: root.c;Layout.fillWidth: true;padding: 12;visible: root.height>=610
                RowLayout {
                    Layout.fillWidth: true;spacing: 14
                    Image { source: root.glyph("message");Layout.preferredWidth: 30;Layout.preferredHeight: 30 }
                    Text { text: "Hazme una pregunta o pídeme que realice una tarea…";color: root.c.muted;font.pixelSize: 15;elide: Text.ElideRight;Layout.fillWidth: true }
                    ActionButton { colors: root.c;glyph: "send";iconSource: root.glyph("send","on_brand");primary: true;Accessible.name: "Escribir una solicitud";onClicked: composer.forceActiveFocus() }
                }
            }
            GridLayout {
                Layout.fillWidth: true;columns: center.width<570 ? 1 : 3;columnSpacing: 12;rowSpacing: 8;visible: root.height>=610
                Repeater {
                    model: [{title:"Analizar pantalla",detail:"Ver lo que hay en tu pantalla",glyph:"screen",action:"screen"},{title:"Abrir aplicación",detail:"Ejecutar programas",glyph:"terminal",action:"application"},{title:"Generar imagen",detail:"Crear imágenes con IA",glyph:"image",action:"image"}]
                    delegate: Button {
                        id: shortcut;required property var modelData;Layout.fillWidth: true;implicitHeight: 72;hoverEnabled: true
                        Accessible.name: modelData.title
                        onClicked: home.quickAction(modelData.action)
                        background: Rectangle { radius: 13;color: shortcut.hovered ? root.c.hover : root.c.surface;border.color: shortcut.activeFocus ? root.c.focus : root.c.border;border.width: shortcut.activeFocus ? 2 : 1 }
                        contentItem: RowLayout {
                            spacing: 11
                            Rectangle { implicitWidth: 38;implicitHeight: 40;radius: 10;color: root.c.selected;Image { anchors.centerIn: parent;width: 25;height: 25;source: root.glyph(shortcut.modelData.glyph) } }
                            ColumnLayout { Layout.fillWidth: true;spacing: 5
                                Text { text: shortcut.modelData.title;color: root.c.text;font.pixelSize: 12;font.weight: Font.DemiBold;elide: Text.ElideRight;Layout.fillWidth: true }
                                Text { text: shortcut.modelData.detail;color: root.c.muted;font.pixelSize: 11;elide: Text.ElideRight;Layout.fillWidth: true }
                            }
                        }
                    }
                }
            }
            ListView {
                id: chat;objectName: "quickConversation";Layout.fillWidth: true;Layout.fillHeight: true;clip: true;spacing: 24
                model: home.conversation;cacheBuffer: 200;reuseItems: true
                ScrollBar.vertical: ScrollBar {}
                delegate: MessageBubble { home: root.home;colors: root.c;width: ListView.view.width }
                property bool followTail: true
                onMovementEnded: followTail = atYEnd
                onContentHeightChanged: if (followTail) Qt.callLater(positionViewAtEnd)
                onCountChanged: if (followTail) Qt.callLater(positionViewAtEnd)
            }
            Rectangle {
                Layout.fillWidth: true;implicitHeight: notice.implicitHeight+16;visible: root.s.notice!=="";radius: 10;color: root.c.selected;border.color: root.c.border
                Text { id: notice;anchors.fill: parent;anchors.margins: 8;text: root.s.notice;color: root.c.text;wrapMode: Text.Wrap;font.pixelSize: 12;textFormat: Text.PlainText }
            }
            GlassCard {
                colors: root.c;Layout.fillWidth: true;padding: 9
                RowLayout {
                    Layout.fillWidth: true;spacing: 9
                    ScrollView {
                        id: inputScroll;Layout.fillWidth: true;Layout.preferredHeight: Math.max(40,Math.min(100,composer.contentHeight+14));clip: true
                        TextArea {
                            id: composer;objectName: "quickComposer";text: home.draft;placeholderText: "Escribe un mensaje a VICTOR…";color: root.c.text;placeholderTextColor: root.c.muted
                            font.pixelSize: 15;wrapMode: TextEdit.Wrap;padding: 8;background: null;selectByMouse: true
                            Accessible.name: "Mensaje a VICTOR";enabled: !root.s.busy
                            onTextChanged: if (text !== home.draft) home.setDraft(text)
                            Keys.onReturnPressed: event => { if (!(event.modifiers & Qt.ShiftModifier)) {root.sendDraft();event.accepted=true;} else event.accepted=false }
                            Keys.onEnterPressed: event => { if (!(event.modifiers & Qt.ShiftModifier)) {root.sendDraft();event.accepted=true;} else event.accepted=false }
                        }
                    }
                    ActionButton { colors: root.c;glyph: "mic";iconSource: root.glyph("mic");Accessible.name: "Micrófono";onPressed: home.microphone("pressed");onReleased: home.microphone("released");onClicked: home.microphone("clicked") }
                    ActionButton { objectName: "quickSend";colors: root.c;Layout.preferredWidth: center.width>550 ? 112 : 48;text: center.width>550 ? "Enviar" : "";glyph: "send";iconSource: root.glyph("send","on_brand");primary: true;enabled: !root.s.busy;Accessible.name: "Enviar mensaje";onClicked: root.sendDraft() }
                    ActionButton { objectName: "quickStop";colors: root.c;glyph: "stop";iconSource: root.glyph("stop");danger: true;Accessible.name: "Detener respuesta";onClicked: home.stop() }
                }
            }
            Loader { Layout.fillWidth: true;active: !root.sideVisible && root.s.music.available;visible: active;sourceComponent: playerComponent }
        }
        ScrollView {
            id: sideScroll
            visible: root.sideVisible;Layout.preferredWidth: root.width>=1300 ? 340 : 310;Layout.fillHeight: true;clip: true;contentWidth: availableWidth
            ColumnLayout {
                width: sideScroll.availableWidth;spacing: 14
                GlassCard {
                    colors: root.c;Layout.fillWidth: true
                    RowLayout { Text { text: "Estado del sistema";font.pixelSize: 14;font.weight: Font.DemiBold;color: root.c.text;Layout.fillWidth: true } Text { text: "● "+root.s.status;font.pixelSize: 11;color: root.c.success } }
                    RowLayout {
                        Layout.fillWidth: true
                        MetricRing { Layout.fillWidth: true;colors: root.c;caption: "CPU";value: root.s.metrics.cpu;accent: root.c.success }
                        MetricRing { Layout.fillWidth: true;colors: root.c;caption: "RAM";value: root.s.metrics.ram;accent: root.c.accent }
                        MetricRing { Layout.fillWidth: true;colors: root.c;caption: "Red";value: root.s.metrics.network;accent: root.c.brand }
                    }
                    Repeater { model: [{label:"Modelo actual",value:root.s.model},{label:"Modo de voz",value:root.s.voice},{label:"Tiempo activo",value:root.s.uptime}]
                        delegate: RowLayout { required property var modelData;Layout.fillWidth: true;Text { text: modelData.label;color: root.c.muted;font.pixelSize: 12 } Text { text: modelData.value;color: root.c.text;font.pixelSize: 12;Layout.fillWidth: true;elide: Text.ElideRight;horizontalAlignment: Text.AlignRight;textFormat: Text.PlainText } }
                    }
                }
                GlassCard {
                    colors: root.c;Layout.fillWidth: true
                    RowLayout { Text { text: "Próximo evento";font.pixelSize: 14;font.weight: Font.DemiBold;color: root.c.text;Layout.fillWidth: true } ActionButton { colors: root.c;text: "Ver agenda →";implicitHeight: 30;onClicked: home.navigate("google") } }
                    RowLayout { Image { source: root.glyph("calendar");Layout.preferredWidth: 30;Layout.preferredHeight: 30 } Text { text: root.s.event;color: root.c.muted;font.pixelSize: 13;wrapMode: Text.Wrap;Layout.fillWidth: true;textFormat: Text.PlainText } }
                }
                GlassCard {
                    colors: root.c;Layout.fillWidth: true
                    RowLayout { Text { text: "Actividad reciente";font.pixelSize: 14;font.weight: Font.DemiBold;color: root.c.text;Layout.fillWidth: true } ActionButton { colors: root.c;text: "Ver todo →";implicitHeight: 30;onClicked: home.navigate("diagnostics") } }
                    Text { visible: root.s.activity.length===0;text: "Tus acciones aparecerán aquí.";color: root.c.muted;font.pixelSize: 12 }
                    Repeater { model: root.s.activity
                        delegate: RowLayout { required property var modelData;Layout.fillWidth: true;Image { source: root.glyph("check");Layout.preferredWidth: 22;Layout.preferredHeight: 22 } Text { text: modelData.title;color: root.c.text;font.pixelSize: 12;Layout.fillWidth: true;elide: Text.ElideRight;textFormat: Text.PlainText } Text { text: modelData.time;color: root.c.muted;font.pixelSize: 11 } }
                    }
                }
                GlassCard {
                    colors: root.c;Layout.fillWidth: true;visible: root.s.whatsapp.length>0
                    RowLayout { Text { text: "WhatsApp · recientes";color: root.c.text;font.weight: Font.DemiBold;Layout.fillWidth: true } ActionButton { colors: root.c;text: "Abrir";onClicked: home.navigate("whatsapp") } }
                    Repeater { model: root.s.whatsapp;delegate: ActionButton { required property var modelData;colors: root.c;text: modelData.name+" · "+modelData.preview;Layout.fillWidth: true;onClicked: home.openWhatsApp(modelData.id) } }
                }
                Loader { Layout.fillWidth: true;active: root.s.music.available;visible: active;sourceComponent: playerComponent }
                ActionButton { colors: root.c;text: "Abrir Spotify";Layout.fillWidth: true;visible: !root.s.music.available;onClicked: home.navigate("spotify") }
            }
        }
    }
    Connections { target: home;function onDraftChanged() { if (composer.text!==home.draft) composer.text=home.draft } function onFocusComposer() { composer.forceActiveFocus() } }
}
