package ai.croix.learning;

import android.os.Bundle;

import com.getcapacitor.BridgeActivity;

public class MainActivity extends BridgeActivity {
    @Override
    public void onCreate(Bundle savedInstanceState) {
        registerPlugin(CroixLocalAIPlugin.class);
        super.onCreate(savedInstanceState);
    }
}
