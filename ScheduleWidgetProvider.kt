import android.app.PendingIntent
import android.appwidget.AppWidgetManager
import android.appwidget.AppWidgetProvider
import android.content.Context
import android.content.Intent
import android.widget.RemoteViews
import java.text.SimpleDateFormat
import java.util.*

class ScheduleWidgetProvider : AppWidgetProvider() {
    private val lessons = listOf(
        "8:00 - Математика",
        "10:00 - Физика",
        "12:00 - Обед",
        "14:00 - Химия",
        "16:00 - История"
    )

    override fun onUpdate(
        context: Context,
        appWidgetManager: AppWidgetManager,
        appWidgetIds: IntArray
    ) {
        for (appWidgetId in appWidgetIds) {
            updateAppWidget(context, appWidgetManager, appWidgetId)
        }
    }

    private fun updateAppWidget(
        context: Context,
        appWidgetManager: AppWidgetManager,
        appWidgetId: Int
    ) {
        val views = RemoteViews(context.packageName, R.layout.widget)
        val currentTime = Calendar.getInstance()
        val currentHour = currentTime.get(Calendar.HOUR_OF_DAY)
        val currentMinute = currentTime.get(Calendar.MINUTE)

        // Найдём текущий и следующий урок
        val currentLesson = lessons.find { 
            val time = it.split(" - ")[0].split(":")[0].toInt()
            val minute = it.split(" - ")[0].split(":")[1].toInt()
            return@find 
                time == currentHour && minute >= currentMinute ||
                (time == currentHour - 1 && minute >= 59) ||
                (time == currentHour + 1 && minute < 1)
        }

        val nextLesson = lessons.find { 
            val time = it.split(" - ")[0].split(":")[0].toInt()
            val minute = it.split(" - ")[0].split(":")[1].toInt()
            return@find 
                time == currentHour && minute > currentMinute ||
                (time == currentHour + 1 && minute < 1) ||
                (time == currentHour + 1 && minute >= 1)
        }

        // Чередуем уроки каждые 5 минут
        val lastUpdate = context.getSharedPreferences("widget_prefs", Context.MODE_PRIVATE)
            .getInt("last_update", 0)
        val now = System.currentTimeMillis()
        val fiveMinutes = 5 * 60 * 1000
        val shouldSwitch = (now - lastUpdate) >= fiveMinutes

        if (shouldSwitch) {
            val editor = context.getSharedPreferences("widget_prefs", Context.MODE_PRIVATE).edit()
            editor.putInt("last_update", now)
            editor.apply()
        }

        val lessonToShow = if (shouldSwitch) {
            if (currentLesson != null && nextLesson != null) {
                if (currentLesson == lessons[0] && nextLesson == lessons[1]) {
                    lessons[2]
                } else if (currentLesson == lessons[1] && nextLesson == lessons[2]) {
                    lessons[3]
                } else if (currentLesson == lessons[2] && nextLesson == lessons[3]) {
                    lessons[4]
                } else if (currentLesson == lessons[3] && nextLesson == lessons[4]) {
                    lessons[0]
                } else {
                    currentLesson
                }
            } else {
                "Нет уроков"
            }
        } else {
            currentLesson ?: "Нет уроков"
        }

        views.setTextViewText(R.id.scheduleTextView, lessonToShow)
        views.setTextViewText(R.id.timeTextView, SimpleDateFormat("HH:mm", Locale.getDefault()).format(currentTime.time))

        val intent = Intent(context, ScheduleWidgetProvider::class.java).apply {
            action = "update"
        }
        val pendingIntent = PendingIntent.getBroadcast(context, 0, intent, PendingIntent.FLAG_UPDATE_CURRENT)
        views.setOnClickPendingIntent(R.id.scheduleTextView, pendingIntent)

        appWidgetManager.updateAppWidget(appWidgetId, views)
    }
}