import QtQuick 2.15
import QtQuick.Layouts 1.15
import QtQuick.Controls 2.15 as Controls
import Qt.labs.platform 1.1
import Qt5Compat.GraphicalEffects
import org.kde.plasma.components as PlasmaComponents
import org.kde.kirigami as Kirigami

Item {
    id: fullRoot

    property var steamData: null
    property bool loading: false
    property bool showCovers: true
    readonly property int contentWidth: 190 * 3 + 8 * 2  // 3 cells + spacing = 586 px

    signal refreshRequested()

    // Force full size at startup — Plasma uses these for desktop applets.
    // Both width AND height follow the content, so there is no surplus space
    // that Qt Quick Layouts could distribute unevenly between the sections.
    implicitWidth: contentWidth + 2 * Kirigami.Units.smallSpacing
    implicitHeight: contentColumn.implicitHeight + 2 * Kirigami.Units.smallSpacing
    width: implicitWidth
    height: implicitHeight
    Layout.minimumWidth: implicitWidth
    Layout.minimumHeight: implicitHeight
    Layout.preferredWidth: implicitWidth
    Layout.preferredHeight: implicitHeight

    function getRecent(idx) {
        if (!steamData || !steamData.recent_games) return null
        return idx < steamData.recent_games.length ? steamData.recent_games[idx] : null
    }

    function getTop(idx) {
        if (!steamData || !steamData.top_games) return null
        return idx < steamData.top_games.length ? steamData.top_games[idx] : null
    }

    function hasProfile() {
        return steamData !== null && steamData.profile !== undefined && steamData.profile !== null
    }

    // Strict bool for profile keys — missing keys in JSON give undefined,
    // which cannot be assigned to bool properties like visible.
    function profileHas(key) {
        if (!hasProfile()) return false
        var v = steamData.profile[key]
        return v !== undefined && v !== null && v !== ""
    }

    // Shared text style for the summary box (white text on dark background)
    component SummaryText: Text {
        color: "white"
        font.pointSize: Kirigami.Theme.defaultFont.pointSize
        Layout.fillWidth: true
        wrapMode: Text.WordWrap
        maximumLineCount: 2
        elide: Text.ElideRight
    }

    ColumnLayout {
        id: contentColumn
        anchors.fill: parent
        anchors.margins: Kirigami.Units.smallSpacing
        spacing: Kirigami.Units.smallSpacing

        // ── Header ──
        RowLayout {
            Layout.preferredWidth: fullRoot.contentWidth
            Layout.alignment: Qt.AlignHCenter

            Kirigami.Icon {
                source: "steam"
                width: Kirigami.Units.iconSizes.medium
                height: Kirigami.Units.iconSizes.medium
            }

            ColumnLayout {
                Layout.fillWidth: true
                spacing: 0

                Text {
                    text: fullRoot.steamData ? fullRoot.steamData.username : "Gametastic for Steam"
                    font.bold: true
                    color: Kirigami.Theme.textColor
                    elide: Text.ElideRight
                    Layout.fillWidth: true
                }

                Text {
                    visible: fullRoot.profileHas("level")
                    text: fullRoot.profileHas("level")
                        ? "Level " + fullRoot.steamData.profile.level +
                          (fullRoot.profileHas("xp") ? "  •  " + fullRoot.steamData.profile.xp + " XP" : "")
                        : ""
                    font.pointSize: Kirigami.Theme.smallFont.pointSize
                    color: Kirigami.Theme.disabledTextColor
                }
            }

            PlasmaComponents.BusyIndicator {
                visible: fullRoot.loading
                running: fullRoot.loading
                Layout.preferredWidth: Kirigami.Units.iconSizes.small
                Layout.preferredHeight: Kirigami.Units.iconSizes.small
            }

            PlasmaComponents.ToolButton {
                icon.name: "view-refresh"
                onClicked: fullRoot.refreshRequested()
                PlasmaComponents.ToolTip.text: "Refresh"
            }
        }

        Kirigami.Separator {
            Layout.preferredWidth: fullRoot.contentWidth
            Layout.alignment: Qt.AlignHCenter
        }

        // ── Recently played (6 games, 2 rows × 3) ──
        Kirigami.Heading {
            level: 3
            text: "Recently played"
            Layout.preferredWidth: fullRoot.contentWidth
            Layout.alignment: Qt.AlignHCenter
        }

        Column {
            Layout.preferredWidth: fullRoot.contentWidth
            Layout.alignment: Qt.AlignHCenter
            spacing: 8

            Row {
                spacing: 8
                GameCell { game: fullRoot.getRecent(0); showCovers: fullRoot.showCovers }
                GameCell { game: fullRoot.getRecent(1); showCovers: fullRoot.showCovers }
                GameCell { game: fullRoot.getRecent(2); showCovers: fullRoot.showCovers }
            }

            Row {
                spacing: 8
                GameCell { game: fullRoot.getRecent(3); showCovers: fullRoot.showCovers }
                GameCell { game: fullRoot.getRecent(4); showCovers: fullRoot.showCovers }
                GameCell { game: fullRoot.getRecent(5); showCovers: fullRoot.showCovers }
            }
        }

        Kirigami.PlaceholderMessage {
            visible: !fullRoot.steamData || !fullRoot.steamData.recent_games
                || fullRoot.steamData.recent_games.length === 0
            Layout.preferredWidth: fullRoot.contentWidth
            Layout.alignment: Qt.AlignHCenter
            text: fullRoot.loading ? "Loading data..." : "No recently played games"
            icon.name: "steam"
        }

        // ── Most played of all time (3 games, one row) ──
        Kirigami.Heading {
            level: 3
            text: "Most played of all time"
            Layout.preferredWidth: fullRoot.contentWidth
            Layout.alignment: Qt.AlignHCenter
            visible: fullRoot.getTop(0) !== null
        }

        Column {
            Layout.preferredWidth: fullRoot.contentWidth
            Layout.alignment: Qt.AlignHCenter
            spacing: 8
            visible: fullRoot.getTop(0) !== null

            Row {
                spacing: 8
                GameCell { game: fullRoot.getTop(0); showCovers: fullRoot.showCovers }
                GameCell { game: fullRoot.getTop(1); showCovers: fullRoot.showCovers }
                GameCell { game: fullRoot.getTop(2); showCovers: fullRoot.showCovers }
            }
        }

        // ── Summary (last row) ──
        // The width matches the game rows above (3 cells of 190 px + 2 × 8 px
        // spacing = 586 px), so the box is never wider than the columns.
        Item {
            Layout.preferredWidth: fullRoot.contentWidth
            Layout.alignment: Qt.AlignHCenter
            Layout.topMargin: Kirigami.Units.smallSpacing  // double spacing before the box
            Layout.preferredHeight: 170
            visible: fullRoot.hasProfile()

            // Background image with rounded corners (same style as GameCell)
            Image {
                id: summaryBg
                anchors.fill: parent
                source: Qt.resolvedUrl("../images/summary.jpg")
                fillMode: Image.PreserveAspectCrop
                asynchronous: true
                visible: false
            }

            Rectangle {
                id: summaryMask
                anchors.fill: parent
                radius: 8
                visible: false
            }

            OpacityMask {
                anchors.fill: parent
                source: summaryBg
                maskSource: summaryMask

                // Dark overlay for readability
                Rectangle {
                    anchors.fill: parent
                    radius: 8
                    gradient: Gradient {
                        GradientStop { position: 0.0; color: "#70000000" }
                        GradientStop { position: 1.0; color: "#E6000000" }
                    }
                    border.color: "#40000000"
                    border.width: 1
                }
            }

            ColumnLayout {
                anchors.fill: parent
                anchors.margins: Kirigami.Units.smallSpacing
                spacing: 6

                Text {
                    text: "Summary"
                    font.bold: true
                    font.pointSize: Kirigami.Theme.defaultFont.pointSize * 1.2
                    color: "white"
                }

                Kirigami.Separator { Layout.fillWidth: true }

                RowLayout {
                    Layout.fillWidth: true
                    spacing: Kirigami.Units.largeSpacing

                    // Left column
                    ColumnLayout {
                        Layout.fillWidth: true
                        spacing: 4

                        SummaryText {
                            visible: fullRoot.profileHas("level")
                            text: fullRoot.profileHas("level")
                                ? "Level " + fullRoot.steamData.profile.level +
                                  (fullRoot.profileHas("xp_needed")
                                      ? "  •  " + fullRoot.steamData.profile.xp_needed + " XP to next level"
                                      : "")
                                : ""
                        }

                        SummaryText {
                            visible: fullRoot.profileHas("total_games")
                            text: fullRoot.profileHas("total_games")
                                ? "Library: " + fullRoot.steamData.profile.total_games + " games (" +
                                  fullRoot.steamData.profile.played_games + " played)"
                                : ""
                        }

                        SummaryText {
                            visible: fullRoot.profileHas("total_hours")
                            text: fullRoot.profileHas("total_hours")
                                ? "Total time: " + fullRoot.steamData.profile.total_hours + " hours" +
                                  (fullRoot.profileHas("badge_count")
                                      ? "  •  Badges: " + fullRoot.steamData.profile.badge_count
                                      : "")
                                : ""
                        }
                    }

                    // Right column
                    ColumnLayout {
                        Layout.fillWidth: true
                        spacing: 4

                        SummaryText {
                            visible: fullRoot.profileHas("currently_playing")
                            text: fullRoot.profileHas("currently_playing")
                                ? "Now playing: " + fullRoot.steamData.profile.currently_playing
                                : ""
                        }

                        SummaryText {
                            visible: fullRoot.profileHas("last_logged_in") && !fullRoot.profileHas("currently_playing")
                            text: fullRoot.profileHas("last_logged_in")
                                ? "Last online: " + fullRoot.steamData.profile.last_logged_in
                                : ""
                        }

                        SummaryText {
                            visible: fullRoot.profileHas("games_played_this_year")
                            text: fullRoot.profileHas("games_played_this_year")
                                ? "Games played this year: " + fullRoot.steamData.profile.games_played_this_year
                                : ""
                        }
                    }
                }
            }
        }

        // Absorbs any surplus space at the bottom, so the distances between
        // sections stay equal (spacing) regardless of the widget height.
        Item {
            Layout.fillWidth: true
            Layout.fillHeight: true
        }
    }
}
