import QtQuick 2.15
import QtQuick.Layouts 1.15
import Qt5Compat.GraphicalEffects
import org.kde.kirigami as Kirigami

Item {
    id: cellRoot

    property var game: null
    property bool showCovers: true

    // 2:3 format (width:height = 2:3)
    width: 190
    height: 285
    visible: game !== null

    property bool coverVisible: showCovers && game && game.cover_path
    property int cornerRadius: 8

    // Cover with rounded corners via OpacityMask
    Item {
        anchors.fill: parent
        visible: coverVisible

        Image {
            id: coverImage
            anchors.fill: parent
            source: coverVisible ? "file://" + game.cover_path : ""
            fillMode: Image.PreserveAspectCrop
            asynchronous: true
            visible: false  // Hidden — shown via the mask
        }

        Rectangle {
            id: mask
            anchors.fill: parent
            radius: cellRoot.cornerRadius
            visible: false  // Used only as a mask
        }

        OpacityMask {
            anchors.fill: parent
            source: coverImage
            maskSource: mask

            // Gradient overlay for readable text
            Rectangle {
                anchors.fill: parent
                radius: cellRoot.cornerRadius
                gradient: Gradient {
                    GradientStop { position: 0.0; color: "transparent" }
                    GradientStop { position: 0.5; color: "#60000000" }
                    GradientStop { position: 1.0; color: "#DD000000" }
                }
            }
        }
    }

    // Fallback without cover — rounded corners
    Rectangle {
        anchors.fill: parent
        visible: !coverVisible
        color: Kirigami.Theme.alternateBackgroundColor
        radius: cellRoot.cornerRadius
        border.color: "#40000000"
        border.width: 1
    }

    // Info overlay
    ColumnLayout {
        anchors.left: parent.left
        anchors.right: parent.right
        anchors.bottom: parent.bottom
        anchors.margins: Kirigami.Units.smallSpacing
        spacing: 2

        Text {
            text: game ? game.name : ""
            font.bold: true
            color: "white"
            elide: Text.ElideRight
            Layout.fillWidth: true
            maximumLineCount: 2
            wrapMode: Text.WordWrap
        }

        RowLayout {
            Layout.fillWidth: true
            spacing: Kirigami.Units.smallSpacing

            Text {
                text: game ? game.playtime_formatted : ""
                color: "white"
                font.pointSize: Kirigami.Theme.smallFont.pointSize
            }

            Text {
                text: "•"
                color: "white"
                opacity: 0.5
            }

            Text {
                text: game ? game.last_played_formatted : ""
                color: "white"
                font.pointSize: Kirigami.Theme.smallFont.pointSize
            }

            Item { Layout.fillWidth: true }

            Rectangle {
                visible: game && game.achievements
                width: achText.width + 8
                height: achText.height + 4
                radius: 3
                color: {
                    if (!game || !game.achievements) return "transparent"
                    var pct = game.achievements.percent
                    if (pct >= 80) return "#4CAF50"
                    if (pct >= 40) return "#FFC107"
                    return "#F44336"
                }

                Text {
                    id: achText
                    anchors.centerIn: parent
                    text: game && game.achievements
                        ? game.achievements.unlocked + "/" + game.achievements.total
                        : ""
                    color: "white"
                    font.pointSize: Kirigami.Theme.smallFont.pointSize - 1
                    font.bold: true
                }
            }
        }
    }
}
