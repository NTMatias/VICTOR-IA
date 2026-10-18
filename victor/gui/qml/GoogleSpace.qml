import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

Rectangle {
    id: root;focus: true
    required property QtObject home
    required property QtObject google
    property var c: home.state.colors
    property var s: google.state
    property bool wide: width>=1040
    function glyph(name) { return "image://victorHome/icon/"+name+"/accent/"+home.state.themeVersion }
    function asset(name) { return "../assets/"+name+".svg" }
    function reveal(item) {
        const point=item.mapToItem(content,0,0)
        scroll.contentItem.contentY=Math.max(0,Math.min(point.y,scroll.contentItem.contentHeight-scroll.availableHeight))
    }
    color: c.background
    ScrollView {
        id: scroll;objectName: "quickGoogleScroll";anchors.fill: parent;anchors.margins: root.width<600 ? 14 : 24;clip: true;contentWidth: availableWidth
        ColumnLayout {
            id: content;width: scroll.availableWidth;spacing: 14
            Text { text: "CONEXIONES / GOOGLE";color: root.c.muted;font.pixelSize: 12 }
            GridLayout {
                columns: root.width<650 ? 1 : 2;Layout.fillWidth: true
                ColumnLayout {
                    Layout.fillWidth: true;spacing: 6
                    Text { text: "Tu espacio Google";color: root.c.text;font.pixelSize: 30;font.weight: Font.DemiBold;Layout.fillWidth: true;wrapMode: Text.Wrap }
                    Text { text: "Agenda, correo y archivos. Conecta tus servicios y accede a todo desde un solo lugar.";color: root.c.muted;font.pixelSize: 14;Layout.fillWidth: true;wrapMode: Text.Wrap }
                }
                ActionButton { objectName: "quickGoogleConnect";colors: root.c;text: "Conectar Google";iconSource: root.asset("google");primary: true;onClicked: google.action("connect") }
            }
            GridLayout {
                Layout.fillWidth: true;columns: root.width<650 ? 2 : 5;columnSpacing: 8;rowSpacing: 8
                Repeater {
                    model: [{name:"Spotify",route:"spotify",logo:"spotify"},{name:"Google",route:"google",logo:"google"},{name:"WhatsApp",route:"whatsapp",logo:"whatsapp"},{name:"Telegram",route:"telegram",logo:"telegram"},{name:"Control remoto",route:"remote",logo:"remote"}]
                    delegate: ActionButton { required property var modelData;colors: root.c;text: modelData.name;iconSource: root.asset(modelData.logo);Layout.fillWidth: true;Layout.minimumWidth: 0;primary: modelData.route==="google";onClicked: home.navigate(modelData.route) }
                }
            }
            GlassCard {
                colors: root.c;Layout.fillWidth: true;padding: 12
                GridLayout {
                    Layout.fillWidth: true;columns: root.width<650 ? 1 : 2
                    RowLayout {
                        Layout.fillWidth: true;spacing: 16
                        Image { source: root.asset("google");sourceSize: Qt.size(60,60);Layout.preferredWidth: 48;Layout.preferredHeight: 48 }
                        ColumnLayout {
                            Layout.fillWidth: true
                            Text { text: "Google · tus servicios";color: root.c.text;font.pixelSize: 20;font.weight: Font.DemiBold;Layout.fillWidth: true;wrapMode: Text.Wrap }
                            Text { text: "Administra tu correo, archivos y calendario con los permisos de tu cuenta.";color: root.c.muted;font.pixelSize: 13;Layout.fillWidth: true;wrapMode: Text.Wrap }
                        }
                    }
                    ColumnLayout {
                        ActionButton { colors: root.c;text: "Administrar permisos ↗";iconSource: root.glyph("settings");onClicked: google.action("permissions") }
                        Text { text: root.s.connection;color: root.s.sessionSaved ? root.c.success : root.c.muted;font.pixelSize: 12 }
                    }
                }
                GridLayout {
                    Layout.fillWidth: true;columns: root.wide ? 2 : 1;columnSpacing: 12;rowSpacing: 12
                    GoogleService {
                        colors: root.c;Layout.fillWidth: true;title: "Gmail";subtitle: "Correos y comunicación";logo: root.asset("google-gmail");tint: "#E34C56";decoration: root.asset("mail-art");onOpenRequested: google.action("gmail")
                        Rectangle {
                            width: 76;height: 48;radius: 10;color: Qt.rgba(0.8,0.15,0.23,0.2)
                            Column { anchors.centerIn: parent;Text { text: root.s.unreadLoaded ? String(root.s.unreadCount) : "—";color: root.c.text;font.pixelSize: 22;anchors.horizontalCenter: parent.horizontalCenter } Text { text: root.s.unreadLoaded ? "sin leer cargados" : "Sin consultar";font.pixelSize: 9;color: root.c.text } }
                        }
                        ActionButton { objectName: "quickGoogleCompose";colors: root.c;text: "Redactar";iconSource: root.glyph("edit");onClicked: google.action("compose") }
                        ActionButton { objectName: "quickGoogleUnread";colors: root.c;text: "Bandeja de entrada";iconSource: root.glyph("mail");onClicked: google.action("unread") }
                        ActionButton { colors: root.c;text: "Buscar ↗";iconSource: root.glyph("search");onClicked: google.action("gmail") }
                    }
                    GoogleService {
                        colors: root.c;Layout.fillWidth: true;title: "Drive";subtitle: "Archivos en la nube";logo: root.asset("google-drive");tint: "#318ABD";decoration: root.asset("folder-art");onOpenRequested: google.action("drive")
                        ActionButton { colors: root.c;text: "Subir archivo ↗";iconSource: root.glyph("arrow");onClicked: google.action("drive");ToolTip.visible: hovered;ToolTip.text: "Continúa la subida en Google Drive, en tu navegador." }
                        ActionButton { colors: root.c;text: "Crear carpeta ↗";iconSource: root.glyph("plus");onClicked: google.action("drive");ToolTip.visible: hovered;ToolTip.text: "Crea la carpeta en Google Drive, en tu navegador." }
                        ActionButton { colors: root.c;text: "Buscar";iconSource: root.glyph("search");onClicked: { root.reveal(filesCard);driveSearch.forceActiveFocus() } }
                    }
                }
                GridLayout {
                    Layout.fillWidth: true;columns: root.width<650 ? 1 : root.wide ? 4 : 2;columnSpacing: 10;rowSpacing: 10
                    Repeater {
                        model: [{title:"Calendario",detail:"Eventos y reuniones",key:"calendar",logo:"googlecalendar"},{title:"Contactos",detail:"Personas y grupos",key:"contacts",logo:"googlecontacts"},{title:"Keep",detail:"Notas",key:"keep",logo:"googlekeep"},{title:"Tareas",detail:"Listas y pendientes",key:"tasks",logo:"googletasks"}]
                        delegate: GlassCard {
                            required property var modelData;colors: root.c;Layout.fillWidth: true;padding: 12
                            RowLayout {
                                Image { source: root.asset(modelData.logo);sourceSize: Qt.size(48,48);Layout.preferredWidth: 36;Layout.preferredHeight: 36 }
                                ColumnLayout { Layout.fillWidth: true;Text { text: modelData.title;color: root.c.text;font.pixelSize: 14;font.weight: Font.DemiBold } Text { text: modelData.detail;color: root.c.muted;font.pixelSize: 12;Layout.fillWidth: true;elide: Text.ElideRight } }
                            }
                            ActionButton { colors: root.c;text: "Abrir "+modelData.title+" ↗";Layout.alignment: Qt.AlignHCenter;onClicked: google.action(modelData.key) }
                        }
                    }
                }
            }
            GlassCard {
                id: inboxCard;visible: root.s.inbox;colors: root.c;Layout.fillWidth: true
                RowLayout { Layout.fillWidth: true;Text { text: "Tu bandeja · sin leer";color: root.c.text;font.pixelSize: 18;font.weight: Font.DemiBold;Layout.fillWidth: true } ActionButton { colors: root.c;text: "Cerrar";onClicked: google.action("hideInbox") } }
                GoogleRows { colors: root.c;entries: root.s.mail;logo: root.asset("google-gmail");emptyText: root.s.unreadLoaded ? "No hay mensajes sin leer en esta consulta." : "Pulsa Bandeja de entrada para consultar tus mensajes.";onActivated: index => google.openItem("mail",index) }
            }
            GridLayout {
                Layout.fillWidth: true;columns: root.wide ? 2 : 1;columnSpacing: 14;rowSpacing: 14
                GlassCard {
                    id: filesCard;colors: root.c;Layout.fillWidth: true;Layout.alignment: Qt.AlignTop;padding: 16
                    RowLayout {
                        Image { source: root.asset("google-drive");sourceSize: Qt.size(40,40);Layout.preferredWidth: 32;Layout.preferredHeight: 32 }
                        ColumnLayout { Layout.fillWidth: true;Text { text: "Tus archivos en Drive";color: root.c.text;font.pixelSize: 17;font.weight: Font.DemiBold } Text { text: "Accede, busca y abre tus archivos directamente desde aquí.";color: root.c.muted;font.pixelSize: 12;Layout.fillWidth: true;wrapMode: Text.Wrap } }
                    }
                    RowLayout {
                        Layout.fillWidth: true
                        TextField { id: driveSearch;objectName: "quickGoogleDriveQuery";Layout.fillWidth: true;Layout.minimumWidth: 0;implicitHeight: 42;color: root.c.text;placeholderTextColor: root.c.muted;placeholderText: "Buscar archivos, carpetas o contenido…";Accessible.name: "Buscar archivos en Drive";selectByMouse: true;onAccepted: google.search(text);background: Rectangle { radius: 10;color: root.c.inset;border.color: driveSearch.activeFocus ? root.c.focus : root.c.border } }
                        ActionButton { objectName: "quickGoogleDriveSearch";colors: root.c;iconSource: root.glyph("search");Accessible.name: "Buscar en Drive";onClicked: google.search(driveSearch.text) }
                    }
                    Flow {
                        Layout.fillWidth: true;spacing: 6
                        Repeater {
                            model: [{title:"Todos",key:"all"},{title:"Documentos",key:"document"},{title:"Hojas de cálculo",key:"sheet"},{title:"Presentaciones",key:"slides"}]
                            delegate: ActionButton { required property var modelData;colors: root.c;text: modelData.title;implicitHeight: 34;primary: root.s.filter===modelData.key;onClicked: google.selectFilter(modelData.key) }
                        }
                    }
                    GoogleRows { colors: root.c;entries: root.s.files;logo: root.asset("google-drive");emptyText: root.s.filesLoaded ? "No hay archivos para este filtro." : "Busca para consultar tus archivos de Drive.";onActivated: index => google.openItem("drive",index) }
                    Text { text: root.s.driveStatus;color: root.c.muted;font.pixelSize: 11;Layout.fillWidth: true;wrapMode: Text.Wrap;textFormat: Text.PlainText }
                }
                GlassCard {
                    id: calendarCard;colors: root.c;Layout.fillWidth: true;Layout.alignment: Qt.AlignTop;padding: 16
                    RowLayout {
                        Image { source: root.asset("googlecalendar");sourceSize: Qt.size(40,40);Layout.preferredWidth: 32;Layout.preferredHeight: 32 }
                        Text { text: "Tu calendario";color: root.c.text;font.pixelSize: 17;font.weight: Font.DemiBold;Layout.fillWidth: true }
                        ActionButton { colors: root.c;text: "Abrir ↗";onClicked: google.action("calendar") }
                    }
                    RowLayout { Layout.fillWidth: true;ActionButton { objectName: "quickGoogleEvents";colors: root.c;text: "Actualizar agenda";onClicked: google.action("events") } Text { text: root.s.date;color: root.c.muted;font.pixelSize: 12;Layout.fillWidth: true;horizontalAlignment: Text.AlignRight } }
                    GoogleRows { colors: root.c;entries: root.s.events;compact: true;emptyText: root.s.eventsLoaded ? "No hay eventos próximos." : "Consulta tus próximos eventos con Actualizar agenda.";onActivated: index => google.openItem("events",index) }
                    ActionButton { colors: root.c;text: "Ver calendario completo ↗";Layout.fillWidth: true;onClicked: google.action("calendar") }
                }
            }
            Text { text: root.s.status;color: root.c.muted;font.pixelSize: 12;Layout.fillWidth: true;wrapMode: Text.Wrap;textFormat: Text.PlainText }
        }
    }
    Connections { target: google;function onSectionRequested(index) {root.reveal(index===0 ? calendarCard : index===1 ? inboxCard : filesCard)} }
}
