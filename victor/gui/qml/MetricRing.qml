import QtQuick

Item {
    id: ring
    required property var colors
    required property string caption
    property var value: null
    property color accent: colors.accent
    implicitWidth: 86
    implicitHeight: 112
    Accessible.role: Accessible.StaticText
    Accessible.name: caption + ": " + reading.text
    Canvas {
        id: arc
        width: Math.min(parent.width,82);height: width
        anchors.horizontalCenter: parent.horizontalCenter
        onPaint: {
            const ctx = getContext("2d"); ctx.reset(); ctx.lineWidth = 6;
            ctx.strokeStyle = ring.colors.border; ctx.beginPath();ctx.arc(width/2,height/2,width/2-5,0,Math.PI*2);ctx.stroke();
            if (typeof ring.value === "number" && isFinite(ring.value)) {ctx.strokeStyle=ring.accent;ctx.lineCap="round";ctx.beginPath();ctx.arc(width/2,height/2,width/2-5,-Math.PI/2,-Math.PI/2+Math.PI*2*Math.min(100,ring.value)/100);ctx.stroke();}
        }
        Text { id: reading; anchors.centerIn: parent; color: ring.colors.text; font.pixelSize: 20; font.weight: Font.DemiBold; text: typeof ring.value !== "number" || !isFinite(ring.value) ? "—" : Math.round(ring.value)+(ring.caption === "Red" ? "" : "%") }
    }
    Text { anchors.top: arc.bottom; anchors.topMargin: 8; anchors.horizontalCenter: parent.horizontalCenter; text: ring.caption === "Red" ? "Red · KB/s" : ring.caption; color: ring.colors.muted; font.pixelSize: 11 }
    onValueChanged: arc.requestPaint()
    onColorsChanged: arc.requestPaint()
    onAccentChanged: arc.requestPaint()
}
