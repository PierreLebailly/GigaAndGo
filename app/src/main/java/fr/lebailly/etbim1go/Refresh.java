package fr.lebailly.etbim1go;

import android.app.job.JobInfo;
import android.app.job.JobParameters;
import android.app.job.JobScheduler;
import android.app.job.JobService;
import android.content.ComponentName;
import android.content.Context;
import android.provider.MediaStore;

/** Redessine le widget peu après l'ajout ou la suppression d'un fichier. */
public class Refresh extends JobService {
    static void schedule(Context c) {
        c.getSystemService(JobScheduler.class).schedule(new JobInfo.Builder(1, new ComponentName(c, Refresh.class))
                .addTriggerContentUri(new JobInfo.TriggerContentUri(MediaStore.Files.getContentUri("external"),
                        JobInfo.TriggerContentUri.FLAG_NOTIFY_FOR_DESCENDANTS))
                .setTriggerContentUpdateDelay(5_000).setTriggerContentMaxDelay(60_000).build());
    }

    @Override
    public boolean onStartJob(JobParameters p) {
        new Thread(() -> {
            BimWidget.update(getApplicationContext());
            jobFinished(p, false);
            schedule(getApplicationContext());
        }).start();
        return true;
    }

    @Override
    public boolean onStopJob(JobParameters p) {
        return true;
    }
}
