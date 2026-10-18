import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

Rectangle {
    id: root;focus: true
    required property QtObject home
    required property QtObject sections
    property var c: home.state.colors
    function asset(name) {return "../assets/"+name+".svg"}
    color: c.background
    ScrollView {
        id: scroll;objectName: "quickConnectionsScroll";anchors.fill: parent;anchors.margins: 24;clip: true;contentWidth: availableWidth
        ColumnLayout {
            width: scroll.availableWidth;spacing: 16
            Text { text: "Conexiones";color: root.c.text;font.pixelSize: 32;font.weight: Font.DemiBold }
            Text { text: "Tus servicios favoritos, en un solo lugar. Conecta, gestiona y accede rápidamente desde VICTOR.";color: root.c.muted;font.pixelSize: 14;Layout.fillWidth: true;wrapMode: Text.Wrap }
            ConnectionTile {
                objectName: "quickGoogleHub";colors: root.c;home: root.home;Layout.fillWidth: true;title: "Google";description: "Gmail, Calendario, Drive y más, en un solo lugar";logo: root.asset("google");tint: "#3487F5";status: sections.state.services.google || "Sin comprobar";onOpenRequested: home.navigate("google")
                Repeater {
                    model: [{title:"Gmail",logo:"google-gmail",key:"gmail"},{title:"Calendario",logo:"googlecalendar",key:"calendar"},{title:"Drive",logo:"google-drive",key:"drive"},{title:"Keep",logo:"googlekeep",key:"keep"},{title:"Meet",logo:"google-meet",key:"meet"}]
                    delegate: ActionButton {required property var modelData;colors: root.c;text: modelData.title;iconSource: root.asset(modelData.logo);implicitWidth: 150;onClicked: sections.googleService(modelData.key)}
                }
            }
            GridLayout {
                Layout.fillWidth: true;columns: root.width>=1000 ? 2 : 1;rowSpacing: 16;columnSpacing: 16
                Repeater {
                    model: [{key:"spotify",name:"Spotify",detail:"Música y biblioteca al instante",logo:"spotify",tint:"#00D97F",actions:["Reproducción","Playlists","Descubrimientos"]},{key:"whatsapp",name:"WhatsApp",detail:"Conversaciones y contactos",logo:"whatsapp",tint:"#00D486",actions:["Enviar mensajes","Leer chats"]},{key:"telegram",name:"Telegram",detail:"Tu asistente desde el móvil",logo:"telegram",tint:"#298DFF",actions:["Chats y canales","Notificaciones","Bot"]},{key:"remote",name:"Control remoto",detail:"Dispositivos autorizados",logo:"remote",tint:"#914EFF",actions:["Ver dispositivos","Gestionar acceso","Seguridad"]}]
                    delegate: ConnectionTile {
                        id: service;required property var modelData;colors: root.c;home: root.home;Layout.fillWidth: true
                        title: modelData.name;description: modelData.detail;logo: root.asset(modelData.logo);tint: modelData.tint;status: sections.state.services[modelData.key] || "Sin comprobar";onOpenRequested: home.navigate(modelData.key)
                        Repeater {model: service.modelData.actions;delegate: ActionButton {required property string modelData;colors: root.c;text: modelData;onClicked: home.navigate(service.modelData.key)}}
                    }
                }
            }
        }
    }
}
